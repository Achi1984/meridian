#!/usr/bin/env python3
"""Pair BTC Daytrader exits using the exact decision books retained by the producer."""

import argparse
from collections import Counter
from datetime import datetime, timezone
from decimal import Decimal, InvalidOperation
import hashlib
import json
from pathlib import Path
import re

from btc_daytrader_exit_replay import calculate_report as replay_report
from btc_daytrader_exit_replay import decimal, timestamp


BAR_MS = 15 * 60 * 1000
INSTRUMENT = "BTC-USDT-SWAP"
JOURNAL_VERSION = 1


def _position_id(trade):
    signal_close = timestamp(trade.get("signalClose"))
    observed_at = timestamp(trade.get("observedAt"))
    if signal_close is None or observed_at is None:
        return None
    return f"{INSTRUMENT}:{signal_close}:{observed_at}"


def _valid_journal(bot, as_of):
    journal = bot.get("decisionQuoteJournal")
    if journal is None:
        return None, [], ["journal_not_yet_recorded"]
    producer_error = bot.get("decisionQuoteJournalError")
    if producer_error is not None:
        return journal, [], ["producer_journal_error"]
    if not isinstance(journal, dict) or journal.get("version") != JOURNAL_VERSION:
        return journal, [], ["unsupported_or_invalid_journal"]
    records = journal.get("records")
    if not isinstance(records, list):
        return journal, [], ["invalid_journal_records"]

    issues = ["missing_archive_as_of"] if as_of is None else []
    total = journal.get("totalRecords")
    dropped = journal.get("droppedRecords")
    limit = journal.get("retentionLimit")
    if (not isinstance(total, int) or isinstance(total, bool) or total < len(records)
            or not isinstance(dropped, int) or isinstance(dropped, bool) or dropped < 0
            or total - len(records) != dropped):
        issues.append("invalid_retention_counters")
    if (not isinstance(limit, int) or isinstance(limit, bool) or limit < 1
            or len(records) > limit):
        issues.append("invalid_retention_limit")

    valid, prior_by_bar, previous_order, previous_observed_at = [], {}, None, None
    for index, row in enumerate(records):
        if not isinstance(row, dict):
            issues.append("malformed_journal_row")
            continue
        decision_bar = timestamp(row.get("decisionBar"))
        attempt = row.get("attempt")
        row_id = row.get("id")
        position_id = row.get("positionId")
        if (row.get("exchange") != "OKX" or row.get("instrument") != INSTRUMENT
                or decision_bar is None or decision_bar % BAR_MS
                or not isinstance(attempt, int) or isinstance(attempt, bool) or attempt < 1
                or not isinstance(row_id, str) or not row_id
                or not isinstance(position_id, (str, type(None)))):
            issues.append("malformed_journal_row")
            continue
        order = (decision_bar, attempt)
        if as_of is not None and decision_bar > as_of:
            issues.append("future_decision_bar")
        if previous_order is not None and order < previous_order:
            issues.append("non_chronological_journal")
        previous_order = order
        prior = prior_by_bar.get(decision_bar)
        expected_attempt = prior["attempt"] + 1 if prior else 1
        truncated_first = (index == 0 and isinstance(dropped, int) and dropped > 0
                           and attempt > 1 and isinstance(row.get("retryOf"), str))
        if not truncated_first and (attempt != expected_attempt or
                                     row.get("retryOf") != (prior["id"] if prior else None)):
            issues.append("broken_retry_chain")
        prior_by_bar[decision_bar] = {"attempt": attempt, "id": row_id}

        gap = row.get("gapBefore")
        if gap is not None:
            if not isinstance(gap, dict):
                issues.append("invalid_gap_before")
            else:
                after = timestamp(gap.get("afterDecisionBar"))
                before = timestamp(gap.get("beforeDecisionBar"))
                missed = gap.get("missedBars")
                if (after is None or before != decision_bar or after >= before
                        or not isinstance(missed, int) or isinstance(missed, bool)
                        or missed < 0 or (before - after) // BAR_MS - 1 != missed):
                    issues.append("invalid_gap_before")

        quote_status = row.get("quoteStatus")
        if quote_status == "available":
            # Snapshot asOf is captured before scanning. Quotes collected during
            # this scan have their own later receipt time, used for fill matching.
            if row.get("decision") not in ("entry", "no_entry", "hold", "partial_exit", "exit"):
                issues.append("invalid_decision_type")
            exchange_at = timestamp(row.get("exchangeAt"))
            observed_at = timestamp(row.get("observedAt"))
            bid, ask = decimal(row.get("bid")), decimal(row.get("ask"))
            if (previous_observed_at is not None and observed_at is not None
                    and observed_at < previous_observed_at):
                issues.append("non_chronological_observed_quotes")
            if (exchange_at is None or observed_at is None or exchange_at > observed_at
                    or exchange_at < decision_bar or observed_at < decision_bar
                    or bid is None or ask is None or bid <= 0 or ask < bid):
                issues.append("invalid_decision_quote")
                continue
            previous_observed_at = observed_at
        elif quote_status == "unavailable":
            if row.get("decision") not in ("entry_unavailable", "position_unavailable"):
                issues.append("invalid_decision_type")
        else:
            issues.append("invalid_quote_status")
            continue
        valid.append(row)
    if len({row.get("id") for row in valid}) != len(valid):
        issues.append("duplicate_decision_id")
    return journal, valid, sorted(set(issues))


def _gap_ranges(rows):
    ranges = []
    for row in rows:
        gap = row.get("gapBefore")
        if isinstance(gap, dict):
            first = gap["afterDecisionBar"] + BAR_MS
            last = gap["beforeDecisionBar"] - BAR_MS
            if first <= last:
                ranges.append((first, last))
    by_bar = {}
    for row in rows:
        by_bar.setdefault(row["decisionBar"], []).append(row)
    for bar, attempts in by_bar.items():
        if (all(row.get("quoteStatus") == "unavailable" for row in attempts)
                and not any(
                    later["decisionBar"] == bar and later.get("quoteStatus") == "available"
                    and later["attempt"] > row["attempt"]
                    for row in attempts for later in attempts
                )):
            ranges.append((bar, bar))
    return ranges


def _trade_evidence(trade, rows):
    position_id = _position_id(trade)
    if position_id is None:
        return None, "invalid_position_identity"
    position_rows = [row for row in rows if row.get("positionId") == position_id]
    entries = [row for row in position_rows
               if row.get("decision") == "entry"
               and row.get("quoteStatus") == "available"
               and row.get("observedAt") == trade.get("observedAt")]
    if len(entries) != 1:
        return None, "missing_or_ambiguous_entry_decision"
    entry = entries[0]
    fills = trade.get("fills")
    if not isinstance(fills, list):
        return None, "invalid_fill_list"

    grouped = {}
    for fill in fills:
        if not isinstance(fill, dict):
            return None, "malformed_fill"
        fill_at = timestamp(fill.get("at"))
        if fill_at is None:
            return None, "untimed_fill"
        grouped.setdefault(fill_at, []).append(fill)
    matched_fill_rows = []
    for fill_at, same_quote_fills in grouped.items():
        last_reason = same_quote_fills[-1].get("reason")
        candidates = [
            row for row in position_rows
            if row.get("quoteStatus") == "available"
            and row.get("observedAt") == fill_at
            and row.get("decision") in ("partial_exit", "exit")
            and row.get("reason") == last_reason
        ]
        if len(candidates) != 1:
            return None, "missing_or_ambiguous_fill_decision"
        decision = candidates[0]
        side = trade.get("side")
        expected_side_price = decimal(
            decision.get("bid") if side == "long" else decision.get("ask"))
        if expected_side_price is None or any(
                decimal(fill.get("price")) != expected_side_price
                for fill in same_quote_fills):
            return None, "fill_price_does_not_match_decision_book"
        matched_fill_rows.append(decision)

    if not fills:
        return {
            "rows": position_rows,
            "positionId": position_id,
            "matchedRows": [entry],
        }, None
    if not matched_fill_rows:
        return None, "no_fill_decisions"
    last_fill_at = max(grouped)
    last_fill_bar = max(row["decisionBar"] for row in matched_fill_rows)
    rows_in_trade = [
        row for row in position_rows
        if entry["decisionBar"] <= row["decisionBar"] <= last_fill_bar
        and (row.get("quoteStatus") == "unavailable"
             or row.get("observedAt", last_fill_at + 1) <= last_fill_at)
    ]
    # Unavailable rows are retained so missing-slot coverage can be checked.
    return {
        "rows": rows_in_trade,
        "positionId": position_id,
        "matchedRows": [entry, *matched_fill_rows],
    }, None


def _source_quote(row):
    return {
        "close": row["decisionBar"],
        "quote": {
            "at": row["exchangeAt"],
            "observedAt": row["observedAt"],
            "bid": row["bid"],
            "ask": row["ask"],
        },
    }


def _day(trade):
    stamp = timestamp(trade.get("signalClose")) or timestamp(trade.get("observedAt"))
    return (datetime.fromtimestamp(stamp / 1000, timezone.utc).date().isoformat()
            if stamp is not None else "unknown")


def _empty_summary():
    return {
        "archivedClosedTrades": 0, "paired": 0, "excluded": 0, "exclusions": {},
        "referenceNetUSDT": Decimal(0), "fullAtTP1NetUSDT": Decimal(0),
        "differenceUSDT": Decimal(0),
    }


def _add_summary(target, source):
    for key, value in source.items():
        if key == "exclusions":
            for name, count in value.items():
                target[key][name] = target[key].get(name, 0) + count
        elif key in ("referenceNetUSDT", "fullAtTP1NetUSDT", "differenceUSDT"):
            target[key] += Decimal(str(value))
        else:
            target[key] += value


def _decimal_text(value):
    return "0" if value == 0 else format(value.normalize(), "f")


def _excluded(report, trade, index, reason):
    side = trade.get("side") if trade.get("side") in ("long", "short") else "unknown"
    day = _day(trade)
    report["counts"]["decisionEvidenceExcluded"] += 1
    report["counts"]["decisionEvidenceExclusions"][reason] = (
        report["counts"]["decisionEvidenceExclusions"].get(reason, 0) + 1)
    report["cases"].append({
        "archiveIndex": index, "id": _position_id(trade), "tradingDay": day,
        "side": side, "status": "decision_evidence_excluded", "exclusions": [reason],
    })
    if day not in report["byTradingDay"]:
        report["byTradingDay"][day] = {
            key: _empty_summary() for key in ("long", "short", "unknown")
        }
    for summary in (report["bySide"].get(side),
                    report["byTradingDay"][day][side]):
        if summary is None:
            continue
        summary["archivedClosedTrades"] += 1
        summary["excluded"] += 1
        summary["exclusions"][reason] = summary["exclusions"].get(reason, 0) + 1


def _merge_reports(target, source, original_index):
    for key, value in source["counts"].items():
        if isinstance(value, int) and not isinstance(value, bool):
            target["counts"][key] = target["counts"].get(key, 0) + value
    for side, summary in source["bySide"].items():
        _add_summary(target["bySide"][side], summary)
    for day, sides in source["byTradingDay"].items():
        target["byTradingDay"].setdefault(
            day, {key: _empty_summary() for key in ("long", "short", "unknown")})
        for side, summary in sides.items():
            _add_summary(target["byTradingDay"][day][side], summary)
    for case in source["cases"]:
        target["cases"].append({**case, "archiveIndex": original_index})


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
    market = document.get("marketTrend")
    bot = market.get("daytrader") if isinstance(market, dict) else None
    if not isinstance(bot, dict):
        raise ValueError("archive must contain marketTrend.daytrader")
    trades = bot.get("trades", [])
    if not isinstance(trades, list):
        raise ValueError("marketTrend.daytrader.trades must be an array")

    as_of = timestamp(document.get("asOf"))
    journal, rows, journal_issues = _valid_journal(bot, as_of)
    journal_rows = journal.get("records") if isinstance(journal, dict) else None
    retained_rows = len(journal_rows) if isinstance(journal_rows, list) else 0
    available_rows = [row for row in rows if row.get("quoteStatus") == "available"]
    unavailable_count = sum(row.get("quoteStatus") == "unavailable" for row in rows)
    duplicate_count = sum(row.get("duplicateObservation") is True for row in rows)
    retry_count = sum(row.get("attempt", 1) > 1 for row in rows)

    empty_document = {
        "asOf": as_of,
        "marketTrend": {
            "daytrader": {"trades": [], "closedCount": 0},
            "entryComparison": {"journal": []},
        },
    }
    report = replay_report(empty_document)
    report["counts"].update({
        "decisionEvidenceExcluded": 0,
        "decisionEvidenceExclusions": {},
        "matchedDecisionRows": 0,
        "multipleFillsOnOneDecision": 0,
    })
    report["bySide"] = {side: _empty_summary() for side in ("long", "short")}
    report["byTradingDay"] = {}
    report["cases"] = []

    trade_ids = Counter(_position_id(trade) for trade in trades if isinstance(trade, dict))
    observed_entries = {row.get("positionId") for row in rows if row.get("decision") == "entry"}
    forward_closed_count = sum(count == 1 for key, count in trade_ids.items()
                               if key is not None and key in observed_entries)
    for index, trade in enumerate(trades):
        if not isinstance(trade, dict):
            _excluded(report, {}, index, "malformed_trade")
            report["counts"]["malformedOrNotClosed"] += 1
            continue
        if _position_id(trade) and trade_ids[_position_id(trade)] > 1:
            _excluded(report, trade, index, "duplicate_archived_position_identity")
            continue
        if journal is None:
            _excluded(report, trade, index, "decision_journal_not_recorded")
            continue
        if journal_issues:
            _excluded(report, trade, index, "invalid_or_incomplete_decision_journal")
            continue
        evidence, issue = _trade_evidence(trade, rows)
        if issue:
            _excluded(report, trade, index, issue)
            continue

        position_rows = evidence["rows"]
        last_fill = max((timestamp(fill.get("at")) for fill in trade.get("fills", [])
                         if isinstance(fill, dict) and timestamp(fill.get("at")) is not None),
                        default=timestamp(trade.get("observedAt")))
        quote_rows = [
            row for row in position_rows
            if row.get("quoteStatus") == "available"
            and timestamp(trade.get("observedAt")) <= row["observedAt"] <= last_fill
        ]
        conflicts = {}
        for row in quote_rows:
            signature = (row["exchangeAt"], row["observedAt"], str(row["bid"]), str(row["ask"]))
            conflicts.setdefault(row["observedAt"], set()).add(signature)
        if any(len(signatures) > 1 for signatures in conflicts.values()):
            _excluded(report, trade, index, "conflicting_decision_quotes")
            continue

        journal_rows = [_source_quote(row) for row in quote_rows]
        for first, last in _gap_ranges(position_rows):
            journal_rows.append({"status": "missed", "first": first, "last": last})
        scoped = {
            "asOf": last_fill,
            "marketTrend": {
                "daytrader": {"trades": [trade], "closedCount": 1},
                "entryComparison": {"journal": journal_rows},
            },
        }
        source = replay_report(scoped)
        _merge_reports(report, source, index)
        case = report["cases"][-1]
        if case.get("status") == "paired":
            recorded_net = sum(
                (decimal(fill.get("pnlBeforeFundingUSDT"))
                 for fill in trade["fills"]), Decimal(0))
            simulated_net = Decimal(case["referenceNetUSDT"])
            case["recordedReferenceNetUSDT"] = _decimal_text(recorded_net)
            case["referenceReconciliationDeltaUSDT"] = _decimal_text(
                recorded_net - simulated_net)
        report["counts"]["matchedDecisionRows"] += len(
            {row["id"] for row in evidence["matchedRows"]})
        by_time = {}
        for fill in trade.get("fills", []):
            if isinstance(fill, dict) and timestamp(fill.get("at")) is not None:
                by_time.setdefault(fill["at"], 0)
                by_time[fill["at"]] += 1
        report["counts"]["multipleFillsOnOneDecision"] += sum(
            count > 1 for count in by_time.values())

    report["counts"]["retainedTrades"] = len(trades)
    report["counts"]["openPositionNotCompared"] = int(isinstance(bot.get("position"), dict))
    report["counts"]["invalidDecisionQuoteRows"] = journal_issues.count("invalid_decision_quote")
    report["counts"]["decisionJournalIssues"] = journal_issues
    report["counts"]["unavailableDecisionQuotes"] = unavailable_count
    report["counts"]["decisionRetries"] = retry_count
    report["counts"]["duplicateDecisionObservations"] = duplicate_count
    dropped_count = journal.get("droppedRecords") if isinstance(journal, dict) else None
    if not isinstance(dropped_count, int) or isinstance(dropped_count, bool) or dropped_count < 0:
        dropped_count = None
    report["counts"]["journalRowsDropped"] = (
        dropped_count)
    report["archivedLifetimeClosedTrades"] = bot.get("closedCount")
    report["archivedClosedTradeJournalTruncated"] = (
        bot.get("closedCount") > len(trades)
        if isinstance(bot.get("closedCount"), int) and not isinstance(bot.get("closedCount"), bool)
        and bot.get("closedCount") >= 0
        else None)
    report["quoteJournalRows"] = retained_rows
    report["validQuoteObservations"] = len(available_rows)
    report["quoteObservationsFrom"] = min(
        (row["observedAt"] for row in available_rows), default=None)
    report["quoteObservationsTo"] = max(
        (row["observedAt"] for row in available_rows), default=None)
    report["quoteJournalRetentionLimit"] = (
        journal.get("retentionLimit") if isinstance(journal, dict) else None)
    report["quoteJournalTruncation"] = (
        dropped_count > 0 if dropped_count is not None else None)

    tp1_pairs = timeout_pairs = different_exit_pairs = 0
    for case in report["cases"]:
        if case.get("status") != "paired":
            continue
        ref_fills = case.get("referenceFills", [])
        alt_fills = case.get("fullAtTP1Fills", [])
        if any(fill.get("reason") == "tp1" for fill in ref_fills):
            tp1_pairs += 1
        ref_path = [(fill.get("reason"), fill.get("at"), fill.get("price"),
                     fill.get("fraction")) for fill in ref_fills]
        alt_path = [(fill.get("reason"), fill.get("at"), fill.get("price"),
                     fill.get("fraction")) for fill in alt_fills]
        if (ref_path == alt_path and ref_path
                and all(reason == "timeout" for reason, *_ in ref_path)):
            case["exitComparison"] = "comparable_timeout_only"
            timeout_pairs += 1
        elif ref_path == alt_path:
            case["exitComparison"] = "same_exit_path"
        else:
            case["exitComparison"] = "genuinely_different_exits"
            different_exit_pairs += 1
    report["pairedExitSummary"] = {
        "paired": sum(report["bySide"][side]["paired"] for side in ("long", "short")),
        "tp1ReachedPairs": tp1_pairs,
        "comparableTimeoutOnlyPairs": timeout_pairs,
        "genuinelyDifferentExitPairs": different_exit_pairs,
    }
    report["pairedRealizedUSDTBeforeFunding"] = {
        key: _decimal_text(sum(
            (Decimal(report["bySide"][side][source_key])
             for side in ("long", "short")), Decimal(0)))
        for key, source_key in (
            ("reference", "referenceNetUSDT"),
            ("fullAtTP1", "fullAtTP1NetUSDT"),
            ("difference", "differenceUSDT"),
        )
    }
    recorded_reference_net = sum(
        (Decimal(case["recordedReferenceNetUSDT"])
         for case in report["cases"] if "recordedReferenceNetUSDT" in case),
        Decimal(0),
    )
    report["pairedRealizedUSDTBeforeFunding"]["recordedReference"] = _decimal_text(
        recorded_reference_net)
    report["pairedRealizedUSDTBeforeFunding"]["referenceReconciliationDelta"] = _decimal_text(
        recorded_reference_net
        - Decimal(report["pairedRealizedUSDTBeforeFunding"]["reference"]))
    has_open_position = isinstance(bot.get("position"), dict)
    if journal is None:
        state = "no_journal_yet"
        message = ("No decision quote journal has been recorded yet."
                   + (" An open trade is also present." if has_open_position else ""))
    elif trades and journal_issues:
        state = "invalid_journal"
        message = "Journal evidence is incomplete or invalid."
    elif not forward_closed_count and has_open_position:
        state = "open_trades"
        message = "There are open trades, but no completed forward trade to pair yet."
    elif not forward_closed_count:
        if trades and (dropped_count or any(count > 1 for count in trade_ids.values())):
            state = "insufficient_forward_evidence"
            message = "No retained entry could be matched to the archived closed trades."
        else:
            state = "no_completed_forward_trade"
            message = "No completed forward trade has been recorded yet."
    elif has_open_position:
        state = "completed_trades_and_open_trade"
        message = "Completed trades are reported; an open trade remains unpaired."
    else:
        state = "completed_trades"
        message = "Completed forward trades are available for reconciliation."
    report["forwardStatus"] = {"state": state, "message": message,
                               "closedWithRetainedEntry": forward_closed_count}
    report["decisionJournalCoverage"] = {
        "present": isinstance(journal, dict),
        "version": journal.get("version") if isinstance(journal, dict) else None,
        "retainedRows": retained_rows,
        "availableQuotes": len(available_rows),
        "unavailableQuotes": unavailable_count,
        "retries": retry_count,
        "duplicateObservations": duplicate_count,
        "droppedRows": dropped_count,
        "retentionComplete": dropped_count == 0 if dropped_count is not None else None,
        "issues": journal_issues,
        "openPositionPresent": has_open_position,
    }
    report["referenceReconciliation"] = {
        "paired": report["bySide"]["long"]["paired"] + report["bySide"]["short"]["paired"],
        "decisionEvidenceExcluded": report["counts"]["decisionEvidenceExcluded"],
        "nonReproducibleReferenceCases": report["counts"]["nonReproducibleReferenceCases"],
        "missingEntryQuotes": report["counts"]["missingEntryQuotes"],
        "missingFillQuotes": report["counts"]["missingFillQuotes"],
        "futureFillQuotes": report["counts"]["futureFillQuotes"],
        "conflictingFillQuotes": report["counts"]["conflictingFillQuotes"],
        "wrongSideExitQuotes": report["counts"]["exitSideDifferences"],
        "uncoveredMissingQuoteSlots": report["counts"]["uncoveredMissingQuoteSlots"],
    }
    for side in report["bySide"].values():
        for key in ("referenceNetUSDT", "fullAtTP1NetUSDT", "differenceUSDT"):
            side[key] = _decimal_text(side[key])
    for sides in report["byTradingDay"].values():
        for side in sides.values():
            for key in ("referenceNetUSDT", "fullAtTP1NetUSDT", "differenceUSDT"):
                side[key] = _decimal_text(side[key])
    return report


def _json_file(path):
    try:
        return json.loads(Path(path).read_text(encoding="utf-8"))
    except (OSError, UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise argparse.ArgumentTypeError(f"cannot read {path}: {exc}") from exc


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--revision", required=True, help="Full Git SHA pinning the archived input")
    parser.add_argument("--input", required=True, type=Path, help="Archived short-radar.json")
    parser.add_argument("--output", type=Path, help="JSON output file (default: stdout)")
    args = parser.parse_args()
    try:
        raw = args.input.read_bytes()
        document = json.loads(raw)
        result = build_report(
            document, args.revision, hashlib.sha256(raw).hexdigest())
    except (OSError, UnicodeDecodeError, json.JSONDecodeError, ValueError) as exc:
        parser.error(str(exc))
    rendered = json.dumps(result, indent=2, sort_keys=True, allow_nan=False) + "\n"
    if args.output:
        args.output.write_text(rendered, encoding="utf-8")
    else:
        print(rendered, end="")


if __name__ == "__main__":
    main()

