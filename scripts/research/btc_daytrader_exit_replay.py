#!/usr/bin/env python3
"""Replay archived BTC Daytrader exits on its retained timestamped OKX quotes."""

import argparse
from decimal import Decimal, InvalidOperation, ROUND_HALF_EVEN
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import re


BAR_MS = 15 * 60 * 1000
FEE = Decimal("0.0008")
STOP_MOVE = Decimal("0.01")
TP1_MOVE = Decimal("0.01")
TP2_MOVE = Decimal("0.02")
TP_FRACTIONS = (Decimal("0.4"), Decimal("0.3"))
TIMEOUT_MS = 16 * BAR_MS
QUOTE_MATCH_MS = 1000
GAP_THRESHOLD_MS = BAR_MS + 60_000
REMAINING_QUANTUM = Decimal("0.00000001")
PNL_TOLERANCE = Decimal("0.00000001")


def decimal(value):
    if isinstance(value, bool) or value is None:
        return None
    try:
        result = Decimal(str(value))
    except (InvalidOperation, ValueError):
        return None
    return result if result.is_finite() else None


def timestamp(value):
    return value if isinstance(value, int) and not isinstance(value, bool) and value >= 0 else None


def _quotes_and_misses(document):
    market = document.get("marketTrend")
    if not isinstance(market, dict):
        raise ValueError("archive must contain marketTrend")
    comparison = market.get("entryComparison")
    journal = comparison.get("journal") if isinstance(comparison, dict) else None
    if not isinstance(journal, list):
        raise ValueError("marketTrend.entryComparison.journal must be an array")

    quotes, invalid_quotes, misses, conflicts = [], 0, [], set()
    for row in journal:
        if not isinstance(row, dict):
            continue
        if row.get("status") == "missed":
            first, last = timestamp(row.get("first")), timestamp(row.get("last"))
            if first is not None and last is not None and first <= last:
                misses.append((first, last))
            continue
        quote = row.get("quote")
        if quote is None:
            continue
        observed_at = timestamp(quote.get("observedAt")) if isinstance(quote, dict) else None
        exchange_at = timestamp(quote.get("at")) if isinstance(quote, dict) else None
        bid = decimal(quote.get("bid")) if isinstance(quote, dict) else None
        ask = decimal(quote.get("ask")) if isinstance(quote, dict) else None
        if (observed_at is None or exchange_at is None or exchange_at > observed_at
                or bid is None or ask is None or bid <= 0 or ask < bid):
            invalid_quotes += 1
            continue
        slot = timestamp(row.get("close"))
        if slot is None or slot % BAR_MS:
            slot = observed_at // BAR_MS * BAR_MS
        quotes.append({"at": exchange_at, "observedAt": observed_at, "slot": slot,
                       "bid": bid, "ask": ask})
    quotes.sort(key=lambda quote: (quote["observedAt"], quote["at"]))
    deduplicated = []
    for quote in quotes:
        if deduplicated and quote["observedAt"] == deduplicated[-1]["observedAt"]:
            if quote != deduplicated[-1]:
                invalid_quotes += 1
                conflicts.add(quote["observedAt"])
            continue
        deduplicated.append(quote)
    return market, deduplicated, invalid_quotes, misses, conflicts, len(journal)


def _entry_quote(quotes, observed_at, conflicts):
    candidates = [quote for quote in quotes
                  if 0 <= observed_at - quote["observedAt"] <= QUOTE_MATCH_MS]
    if not candidates or any(quote["observedAt"] in conflicts for quote in candidates):
        return None
    return max(candidates, key=lambda quote: quote["observedAt"])


def _exit_evidence(quotes, fill_at, side, expected_price, conflicts):
    nearby = [quote for quote in quotes
              if abs(fill_at - quote["observedAt"]) <= QUOTE_MATCH_MS]
    if any(quote["observedAt"] in conflicts for quote in nearby):
        return None, "conflicting"
    causal = [quote for quote in nearby if quote["observedAt"] <= fill_at]
    future = [quote for quote in nearby if quote["observedAt"] > fill_at]
    if not causal:
        return None, "future" if future else "missing"
    quote = max(causal, key=lambda candidate: candidate["observedAt"])
    side_price = quote["bid"] if side == "long" else quote["ask"]
    if side_price != expected_price:
        if any((candidate["bid"] if side == "long" else candidate["ask"]) == expected_price
               for candidate in future):
            return None, "future"
        return quote, "wrong_side"
    return quote, None


def _quote_gaps(quotes, start, end, misses):
    relevant = [quote for quote in quotes if start <= quote["observedAt"] <= end]
    gaps = unexplained = missed = uncovered_slots = 0
    for previous, current in zip(relevant, relevant[1:]):
        is_gap = current["observedAt"] - previous["observedAt"] > GAP_THRESHOLD_MS
        if is_gap:
            gaps += 1
        first_slot = previous["slot"] + BAR_MS
        missing_slots = range(first_slot, current["slot"], BAR_MS)
        covered_slots = [slot for slot in missing_slots
                         if any(first <= slot <= last for first, last in misses)]
        missed += len(covered_slots)
        uncovered = [slot for slot in missing_slots
                     if not any(first <= slot <= last for first, last in misses)]
        uncovered_slots += len(uncovered)
        if uncovered or (is_gap and not covered_slots):
            unexplained += 1
    return gaps, unexplained, missed, uncovered_slots


def _pnl(quantity, fraction, side, entry, price):
    sign = Decimal(1) if side == "long" else Decimal(-1)
    return quantity * fraction * (sign * (price - entry) - FEE * (entry + price))


def _make_fill(position, fraction, price, stamp, reason):
    quantity = position["quantity"] * fraction
    return {
        "at": stamp,
        "price": price,
        "fraction": fraction,
        "reason": reason,
        "pnlBeforeFundingUSDT": _pnl(
            position["quantity"], fraction, position["side"], position["entry"], price),
    }


def _simulate(trade, quotes, variant):
    side = trade["side"]
    sign = Decimal(1) if side == "long" else Decimal(-1)
    entry, quantity = trade["entry"], trade["quantity"]
    entry_at = trade["observedAt"]
    stop = entry * (Decimal(1) - sign * STOP_MOVE)
    remaining = Decimal(1)
    fills = []

    for quote in quotes:
        stamp = quote["observedAt"]
        if stamp <= entry_at:
            continue
        price = quote["bid"] if side == "long" else quote["ask"]
        if sign * (price - stop) <= 0:
            fills.append(_make_fill(
                {"quantity": quantity, "side": side, "entry": entry},
                remaining, price, stamp, "stop"))
            return fills
        if stamp - entry_at >= TIMEOUT_MS:
            fills.append(_make_fill(
                {"quantity": quantity, "side": side, "entry": entry},
                remaining, price, stamp, "timeout"))
            return fills
        if variant:
            if sign * (price - entry * (Decimal(1) + sign * TP1_MOVE)) >= 0:
                fills.append(_make_fill(
                    {"quantity": quantity, "side": side, "entry": entry},
                    remaining, price, stamp, "tp1_full"))
                return fills
            continue

        for stage, (move, fraction) in enumerate(zip((TP1_MOVE, TP2_MOVE), TP_FRACTIONS)):
            if len(fills) == stage and sign * (
                    price - entry * (Decimal(1) + sign * move)) >= 0:
                fills.append(_make_fill(
                    {"quantity": quantity, "side": side, "entry": entry},
                    fraction, price, stamp, "tp" + str(stage + 1)))
                remaining = (remaining - fraction).quantize(
                    REMAINING_QUANTUM, rounding=ROUND_HALF_EVEN)
        if fills:
            breakeven = entry * (Decimal(1) + sign * FEE) / (Decimal(1) - sign * FEE)
            stops = [stop, breakeven]
            if len(fills) == 2:
                stops.append(price * (Decimal(1) - sign * STOP_MOVE))
            stop = max(stops) if side == "long" else min(stops)
    return fills


def _valid_trade(trade):
    if not isinstance(trade, dict) or trade.get("side") not in ("long", "short"):
        return None
    entry = decimal(trade.get("entry"))
    quantity = decimal(trade.get("quantity"))
    observed_at = timestamp(trade.get("observedAt"))
    remaining = decimal(trade.get("remaining"))
    fills = trade.get("fills")
    if (entry is None or entry <= 0 or quantity is None or quantity <= 0
            or observed_at is None or remaining != 0 or not isinstance(fills, list)):
        return None
    return {
        "side": trade["side"], "entry": entry, "quantity": quantity,
        "observedAt": observed_at, "fills": fills,
        "signalClose": timestamp(trade.get("signalClose")),
    }


def _complete_fills(fills):
    if not isinstance(fills, list) or not fills:
        return False
    fractions = [decimal(fill.get("fraction")) if isinstance(fill, dict) else None
                 for fill in fills]
    return (all(fraction is not None and fraction > 0 for fraction in fractions)
            and abs(sum(fractions, Decimal(0)) - Decimal(1)) <= REMAINING_QUANTUM)


def _matches_reference(replayed, recorded, quotes, side, conflicts):
    matches = len(replayed) == len(recorded)
    side_differences = missing_fill_quotes = future_fill_quotes = conflicting_fill_quotes = 0
    for index, expected in enumerate(recorded):
        if not isinstance(expected, dict):
            matches = False
            continue
        fill_at = timestamp(expected.get("at"))
        price, fraction = decimal(expected.get("price")), decimal(expected.get("fraction"))
        pnl = decimal(expected.get("pnlBeforeFundingUSDT"))
        quote, evidence_error = (_exit_evidence(quotes, fill_at, side, price, conflicts)
                                 if fill_at is not None and price is not None
                                 else (None, "missing"))
        if evidence_error == "missing":
            missing_fill_quotes += 1
        elif evidence_error == "future":
            future_fill_quotes += 1
        elif evidence_error == "conflicting":
            conflicting_fill_quotes += 1
        elif evidence_error == "wrong_side":
            side_differences += 1
        if index >= len(replayed):
            matches = False
            continue
        actual = replayed[index]
        if (fill_at is None or abs(actual["at"] - fill_at) > QUOTE_MATCH_MS
                or price is None or actual["price"] != price
                or fraction is None or actual["fraction"] != fraction
                or actual["reason"] != expected.get("reason")
                or pnl is None or abs(actual["pnlBeforeFundingUSDT"] - pnl) > PNL_TOLERANCE):
            matches = False
        if evidence_error is not None:
            matches = False
    return (matches, side_differences, missing_fill_quotes, future_fill_quotes,
            conflicting_fill_quotes)


def _wire_fill(fill):
    return {key: (_decimal_text(value) if isinstance(value, Decimal) else value)
            for key, value in fill.items()}


def _decimal_text(value):
    return "0" if value == 0 else format(value.normalize(), "f")


def _trading_day(trade):
    stamp = timestamp(trade.get("signalClose"))
    if stamp is None:
        stamp = timestamp(trade.get("observedAt"))
    if stamp is None:
        return "unknown"
    return datetime.fromtimestamp(stamp / 1000, timezone.utc).date().isoformat()


def _new_daily_side():
    return {
        "archivedClosedTrades": 0, "paired": 0, "excluded": 0, "exclusions": {},
        "referenceNetUSDT": Decimal(0), "fullAtTP1NetUSDT": Decimal(0),
        "differenceUSDT": Decimal(0),
    }


def build_report(document, revision, input_sha256=None):
    if not isinstance(revision, str) or not re.fullmatch(r"[0-9a-f]{40}", revision):
        raise ValueError("revision must be a full lowercase 40-character Git SHA")
    report = calculate_report(document)
    report.update(revision=revision, inputSha256=input_sha256)
    return report


def calculate_report(document):
    """Calculate results directly from captured data, before archive publication."""
    if not isinstance(document, dict):
        raise ValueError("archive input must be a JSON object")
    market, quotes, invalid_quotes, misses, conflicts, journal_rows = _quotes_and_misses(document)
    bot = market.get("daytrader")
    if not isinstance(bot, dict) or not isinstance(bot.get("trades", []), list):
        raise ValueError("marketTrend.daytrader.trades must be an array")
    trades = bot.get("trades", [])
    closed_count = bot.get("closedCount")
    truncated = (closed_count > len(trades) if isinstance(closed_count, int)
                 and not isinstance(closed_count, bool) and closed_count >= len(trades)
                 else None)
    sides = {
        side: _new_daily_side()
        for side in ("long", "short")
    }
    counts = {
        "retainedTrades": len(trades), "malformedOrNotClosed": 0, "missingEntryQuotes": 0,
        "missingFillQuotes": 0, "futureFillQuotes": 0, "conflictingFillQuotes": 0,
        "conflictingPathCases": 0,
        "entrySideDifferences": 0, "exitSideDifferences": 0, "incompleteFillPaths": 0,
        "quoteGapIntervals": 0, "unexplainedQuoteGapCases": 0,
        "explicitMissedIntervalsDuringTrades": 0, "uncoveredMissingQuoteSlots": 0,
        "nonReproducibleReferenceCases": 0,
        "openPositionNotCompared": int(isinstance(bot.get("position"), dict)),
        "invalidQuoteRows": invalid_quotes,
    }
    by_trading_day = {}
    cases = []

    def exclude(index, archived, side, day, status, **details):
        counter = {
            "malformed_or_not_closed": "malformedOrNotClosed",
            "missing_entry_quote": "missingEntryQuotes",
            "entry_side_or_price_difference": "entrySideDifferences",
            "incomplete_archived_fill_path": "incompleteFillPaths",
            "incomplete_replay_fill_path": "incompleteFillPaths",
            "incomplete_variant_fill_path": "incompleteFillPaths",
            "non_reproducible_reference": "nonReproducibleReferenceCases",
        }.get(status)
        if counter:
            counts[counter] += 1
        if day not in by_trading_day:
            by_trading_day[day] = {key: _new_daily_side() for key in ("long", "short", "unknown")}
        summary = by_trading_day[day].get(side, by_trading_day[day]["unknown"])
        summary["excluded"] += 1
        exclusions = details.get("exclusions", [status])
        for reason in exclusions:
            summary["exclusions"][reason] = summary["exclusions"].get(reason, 0) + 1
        if side in sides:
            sides[side]["excluded"] += 1
            for reason in exclusions:
                sides[side]["exclusions"][reason] = (
                    sides[side]["exclusions"].get(reason, 0) + 1)
        case = {"archiveIndex": index, "tradingDay": day, "status": status, **details}
        if side in ("long", "short"):
            case["side"] = side
        if isinstance(archived, dict):
            entry_at = timestamp(archived.get("observedAt"))
            signal_close = timestamp(archived.get("signalClose"))
            case["id"] = str(signal_close or entry_at) if signal_close or entry_at else None
        cases.append(case)

    for index, archived in enumerate(trades):
        side = archived.get("side") if isinstance(archived, dict) else None
        side = side if side in ("long", "short") else "unknown"
        day = _trading_day(archived) if isinstance(archived, dict) else "unknown"
        if day not in by_trading_day:
            by_trading_day[day] = {key: _new_daily_side() for key in ("long", "short", "unknown")}
        trade = _valid_trade(archived)
        if trade is None:
            exclude(index, archived, side, day, "malformed_or_not_closed")
            continue
        side = trade["side"]
        sides[side]["archivedClosedTrades"] += 1
        by_trading_day[day][side]["archivedClosedTrades"] += 1
        if not _complete_fills(trade["fills"]):
            exclude(index, archived, side, day, "incomplete_archived_fill_path",
                    archivedFillCount=len(trade["fills"]))
            continue
        entry_quote = _entry_quote(quotes, trade["observedAt"], conflicts)
        if entry_quote is None:
            exclude(index, archived, side, day, "missing_entry_quote")
            continue
        entry_price = entry_quote["ask"] if side == "long" else entry_quote["bid"]
        if entry_price != trade["entry"]:
            exclude(index, archived, side, day, "entry_side_or_price_difference",
                    recordedEntry=str(trade["entry"]), quoteEntry=str(entry_price))
            continue

        simulated_reference = _simulate(trade, quotes, variant=False)
        start = entry_quote["observedAt"]
        if simulated_reference:
            finish = simulated_reference[-1]["at"]
        elif quotes:
            finish = timestamp(document.get("asOf")) or quotes[-1]["observedAt"]
        else:
            finish = start
        recorded_times = [at for fill in trade["fills"]
                          if (at := timestamp(fill.get("at"))) is not None]
        evidence_end = max([finish, *recorded_times])
        if any(start <= at <= evidence_end and
               all(abs(at - fill_at) > QUOTE_MATCH_MS for fill_at in recorded_times)
               for at in conflicts):
            counts["conflictingPathCases"] += 1
            exclude(index, archived, side, day, "conflicting_path_quote")
            continue
        gap_count, unexplained, missed, uncovered_slots = _quote_gaps(
            quotes, start, finish, misses)
        counts["quoteGapIntervals"] += gap_count
        counts["explicitMissedIntervalsDuringTrades"] += missed
        counts["uncoveredMissingQuoteSlots"] += uncovered_slots
        if unexplained:
            counts["unexplainedQuoteGapCases"] += 1
        if not _complete_fills(simulated_reference):
            exclude(index, archived, side, day, "incomplete_replay_fill_path",
                    archivedFillCount=len(trade["fills"]),
                    replayedFillCount=len(simulated_reference),
                    quoteGapIntervals=gap_count, explicitMissedIntervals=missed,
                    uncoveredMissingQuoteSlots=uncovered_slots)
            continue
        (matches, exit_sides, missing_fill_quotes, future_fill_quotes,
         conflicting_fill_quotes) = _matches_reference(
            simulated_reference, trade["fills"], quotes, side, conflicts)
        counts["exitSideDifferences"] += exit_sides
        counts["missingFillQuotes"] += missing_fill_quotes
        counts["futureFillQuotes"] += future_fill_quotes
        counts["conflictingFillQuotes"] += conflicting_fill_quotes
        exclusions = []
        if missing_fill_quotes:
            exclusions.append("missing_exit_quote")
        if future_fill_quotes:
            exclusions.append("future_exit_quote")
        if conflicting_fill_quotes:
            exclusions.append("conflicting_exit_quote")
        if exit_sides:
            exclusions.append("wrong_side_exit_quote")
        if not matches:
            exclusions.append("non_reproducible_reference")
            counts["nonReproducibleReferenceCases"] += 1
        if unexplained:
            exclusions.append("uncovered_missing_quote_slots")
        if exclusions:
            exclude(index, archived, side, day, "excluded",
                    exclusions=exclusions, referenceFillCount=len(trade["fills"]),
                    replayedFillCount=len(simulated_reference),
                    quoteGapIntervals=gap_count, explicitMissedIntervals=missed,
                    uncoveredMissingQuoteSlots=uncovered_slots)
            continue

        simulated_variant = _simulate(trade, quotes, variant=True)
        if not _complete_fills(simulated_variant):
            exclude(index, archived, side, day, "incomplete_variant_fill_path",
                    archivedFillCount=len(trade["fills"]),
                    variantFillCount=len(simulated_variant),
                    quoteGapIntervals=gap_count, explicitMissedIntervals=missed,
                    uncoveredMissingQuoteSlots=uncovered_slots)
            continue
        reference_net = sum((fill["pnlBeforeFundingUSDT"] for fill in simulated_reference),
                            Decimal(0))
        variant_net = sum((fill["pnlBeforeFundingUSDT"] for fill in simulated_variant), Decimal(0))
        summary = sides[side]
        summary["paired"] += 1
        summary["referenceNetUSDT"] += reference_net
        summary["fullAtTP1NetUSDT"] += variant_net
        summary["differenceUSDT"] += variant_net - reference_net
        day_summary = by_trading_day[day][side]
        day_summary["paired"] += 1
        day_summary["referenceNetUSDT"] += reference_net
        day_summary["fullAtTP1NetUSDT"] += variant_net
        day_summary["differenceUSDT"] += variant_net - reference_net
        cases.append({
            "archiveIndex": index, "id": str(trade["signalClose"] or trade["observedAt"]),
            "tradingDay": day, "side": side, "status": "paired",
            "quoteGapIntervals": gap_count, "explicitMissedIntervals": missed,
            "referenceFills": [_wire_fill(fill) for fill in simulated_reference],
            "fullAtTP1Fills": [_wire_fill(fill) for fill in simulated_variant],
            "referenceNetUSDT": _decimal_text(reference_net),
            "fullAtTP1NetUSDT": _decimal_text(variant_net),
            "differenceUSDT": _decimal_text(variant_net - reference_net),
        })

    as_of = timestamp(document.get("asOf"))
    quote_times = [quote["observedAt"] for quote in quotes]
    return {
        "study": "btc-daytrader-full-at-tp1-v1",
        "instrument": "OKX BTC-USDT-SWAP",
        "asOf": as_of,
        "quoteJournalRows": journal_rows,
        "validQuoteObservations": len(quotes),
        "quoteObservationsFrom": min(quote_times) if quote_times else None,
        "quoteObservationsTo": max(quote_times) if quote_times else None,
        "quoteJournalRetentionLimit": 672,
        "quoteJournalTruncation": "unknown",
        "archivedLifetimeClosedTrades": closed_count if isinstance(closed_count, int)
        and not isinstance(closed_count, bool) and closed_count >= 0 else None,
        "archivedClosedTradeJournalTruncated": truncated,
        "currency": "USDT",
        "pnlBasis": "realized before funding",
        "feePerSide": str(FEE),
        "sameEntryQuantity": True,
        "quoteRule": "observedAt must be causal and within 1000 ms before recorded entry/fill",
        "quoteGapRule": f"gaps over {GAP_THRESHOLD_MS} ms are counted; each missing 15m slot "
        "must be explicitly covered; never interpolated",
        "referenceRule": "sampled stop first; then 16x15m timeout; then staged TP1 40%, TP2 30%; "
        "breakeven/trailing stop per source",
        "variantRule": "identical entry, quantity, fees and stop/timeout; close all remaining "
        "quantity at first sampled TP1",
        "counts": counts,
        "bySide": {
            side: {key: (_decimal_text(value) if isinstance(value, Decimal) else value)
                   for key, value in summary.items()}
            for side, summary in sides.items()
        },
        "byTradingDay": {
            day: {
                side: {key: (_decimal_text(value) if isinstance(value, Decimal) else value)
                       for key, value in summary.items()}
                for side, summary in day_sides.items()
            }
            for day, day_sides in sorted(by_trading_day.items())
        },
        "cases": cases,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--revision", required=True, help="Full Git SHA pinning the archived input")
    parser.add_argument("--input", required=True, type=Path, help="Archived short-radar.json")
    parser.add_argument("--output", type=Path, help="JSON output file (default: stdout)")
    args = parser.parse_args()
    try:
        raw = args.input.read_bytes()
        document = json.loads(raw)
        result = build_report(document, args.revision, hashlib.sha256(raw).hexdigest())
    except (OSError, UnicodeDecodeError, json.JSONDecodeError, ValueError) as exc:
        parser.error(str(exc))
    rendered = json.dumps(result, indent=2, sort_keys=True, allow_nan=False) + "\n"
    if args.output:
        args.output.write_text(rendered, encoding="utf-8")
    else:
        print(rendered, end="")


if __name__ == "__main__":
    main()
