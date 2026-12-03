#!/usr/bin/env python3
"""Replay archived BTC Daytrader exits on its retained timestamped OKX quotes."""

import argparse
from decimal import Decimal, InvalidOperation, ROUND_HALF_EVEN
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

    quotes, invalid_quotes, misses = [], 0, []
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
        quotes.append({"at": exchange_at, "observedAt": observed_at, "bid": bid, "ask": ask})
    quotes.sort(key=lambda quote: (quote["observedAt"], quote["at"]))
    deduplicated = []
    for quote in quotes:
        if deduplicated and quote["observedAt"] == deduplicated[-1]["observedAt"]:
            if quote != deduplicated[-1]:
                invalid_quotes += 1
            continue
        deduplicated.append(quote)
    return market, deduplicated, invalid_quotes, misses, len(journal)


def _entry_quote(quotes, observed_at):
    candidates = [quote for quote in quotes
                  if 0 <= observed_at - quote["observedAt"] <= QUOTE_MATCH_MS]
    return max(candidates, key=lambda quote: quote["observedAt"]) if candidates else None


def _fill_quote(quotes, fill_at):
    candidates = [quote for quote in quotes
                  if 0 <= fill_at - quote["observedAt"] <= QUOTE_MATCH_MS]
    return max(candidates, key=lambda quote: quote["observedAt"]) if candidates else None


def _quote_gaps(quotes, start, end, misses):
    relevant = [quote for quote in quotes if start <= quote["observedAt"] <= end]
    gaps, unexplained, missed = 0, 0, 0
    for first, last in misses:
        if first <= end and last >= start:
            missed += 1
    for previous, current in zip(relevant, relevant[1:]):
        if current["observedAt"] - previous["observedAt"] <= GAP_THRESHOLD_MS:
            continue
        gaps += 1
        if not any(first <= current["observedAt"] and last >= previous["observedAt"]
                   for first, last in misses):
            unexplained += 1
    return gaps, unexplained, missed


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


def _matches_reference(replayed, recorded, quotes, side):
    matches = len(replayed) == len(recorded)
    side_differences, missing_fill_quotes = 0, 0
    for index, expected in enumerate(recorded):
        if not isinstance(expected, dict):
            matches = False
            continue
        fill_at = timestamp(expected.get("at"))
        price, fraction = decimal(expected.get("price")), decimal(expected.get("fraction"))
        pnl = decimal(expected.get("pnlBeforeFundingUSDT"))
        quote = _fill_quote(quotes, fill_at) if fill_at is not None else None
        if quote is None:
            missing_fill_quotes += 1
        side_price = (quote["bid"] if side == "long" else quote["ask"]) if quote else None
        if quote is not None and price is not None and side_price != price:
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
    return matches, side_differences, missing_fill_quotes


def _wire_fill(fill):
    return {key: (_decimal_text(value) if isinstance(value, Decimal) else value)
            for key, value in fill.items()}


def _decimal_text(value):
    return "0" if value == 0 else format(value.normalize(), "f")


def build_report(document, revision, input_sha256=None):
    if not isinstance(revision, str) or not re.fullmatch(r"[0-9a-f]{40}", revision):
        raise ValueError("revision must be a full lowercase 40-character Git SHA")
    if not isinstance(document, dict):
        raise ValueError("archive input must be a JSON object")
    market, quotes, invalid_quotes, misses, journal_rows = _quotes_and_misses(document)
    bot = market.get("daytrader")
    if not isinstance(bot, dict) or not isinstance(bot.get("trades", []), list):
        raise ValueError("marketTrend.daytrader.trades must be an array")
    trades = bot.get("trades", [])
    closed_count = bot.get("closedCount")
    truncated = (closed_count > len(trades) if isinstance(closed_count, int)
                 and not isinstance(closed_count, bool) and closed_count >= len(trades)
                 else None)
    sides = {
        side: {"archivedClosedTrades": 0, "paired": 0, "referenceNetUSDT": Decimal(0),
               "fullAtTP1NetUSDT": Decimal(0), "differenceUSDT": Decimal(0)}
        for side in ("long", "short")
    }
    counts = {
        "retainedTrades": len(trades), "malformedOrNotClosed": 0, "missingEntryQuotes": 0,
        "missingFillQuotes": 0, "entrySideDifferences": 0, "exitSideDifferences": 0,
        "quoteGapIntervals": 0, "unexplainedQuoteGapCases": 0,
        "explicitMissedIntervalsDuringTrades": 0, "nonReproducibleReferenceCases": 0,
        "openPositionNotCompared": int(isinstance(bot.get("position"), dict)),
        "invalidQuoteRows": invalid_quotes,
    }
    cases = []
    for index, archived in enumerate(trades):
        trade = _valid_trade(archived)
        if trade is None:
            counts["malformedOrNotClosed"] += 1
            cases.append({"archiveIndex": index, "status": "malformed_or_not_closed"})
            continue
        side = trade["side"]
        sides[side]["archivedClosedTrades"] += 1
        identity = (str(trade["signalClose"]) if trade["signalClose"] is not None
                    else str(trade["observedAt"]))
        entry_quote = _entry_quote(quotes, trade["observedAt"])
        if entry_quote is None:
            counts["missingEntryQuotes"] += 1
            cases.append({"archiveIndex": index, "id": identity, "side": side,
                          "status": "missing_entry_quote"})
            continue
        entry_price = entry_quote["ask"] if side == "long" else entry_quote["bid"]
        if entry_price != trade["entry"]:
            counts["entrySideDifferences"] += 1
            cases.append({"archiveIndex": index, "id": identity, "side": side,
                          "status": "entry_side_or_price_difference",
                          "recordedEntry": str(trade["entry"]),
                          "quoteEntry": str(entry_price)})
            continue

        simulated_reference = _simulate(trade, quotes, variant=False)
        start = entry_quote["observedAt"]
        if simulated_reference:
            finish = simulated_reference[-1]["at"]
        elif quotes:
            finish = timestamp(document.get("asOf")) or quotes[-1]["observedAt"]
        else:
            finish = start
        gap_count, unexplained, missed = _quote_gaps(quotes, start, finish, misses)
        counts["quoteGapIntervals"] += gap_count
        counts["explicitMissedIntervalsDuringTrades"] += missed
        if unexplained:
            counts["unexplainedQuoteGapCases"] += 1
        matches, exit_sides, missing_fill_quotes = _matches_reference(
            simulated_reference, trade["fills"], quotes, side)
        counts["exitSideDifferences"] += exit_sides
        counts["missingFillQuotes"] += missing_fill_quotes
        if not matches:
            counts["nonReproducibleReferenceCases"] += 1
        if not matches or unexplained:
            cases.append({"archiveIndex": index, "id": identity, "side": side,
                          "status": "non_reproducible_reference" if not matches
                          else "unexplained_quote_gap",
                          "referenceFillCount": len(trade["fills"]),
                          "replayedFillCount": len(simulated_reference),
                          "quoteGapIntervals": gap_count, "explicitMissedIntervals": missed})
            continue

        simulated_variant = _simulate(trade, quotes, variant=True)
        reference_net = sum((fill["pnlBeforeFundingUSDT"] for fill in simulated_reference),
                            Decimal(0))
        variant_net = sum((fill["pnlBeforeFundingUSDT"] for fill in simulated_variant), Decimal(0))
        summary = sides[side]
        summary["paired"] += 1
        summary["referenceNetUSDT"] += reference_net
        summary["fullAtTP1NetUSDT"] += variant_net
        summary["differenceUSDT"] += variant_net - reference_net
        cases.append({
            "archiveIndex": index, "id": identity, "side": side, "status": "paired",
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
        "revision": revision,
        "inputSha256": input_sha256,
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
        "quoteGapRule": f"gaps over {GAP_THRESHOLD_MS} ms are counted; never interpolated; "
        "unexplained gaps disqualify a pair",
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
