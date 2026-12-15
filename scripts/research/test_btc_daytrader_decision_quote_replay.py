import unittest
from decimal import Decimal
from unittest.mock import patch

import short_radar as producer
from btc_daytrader_decision_quote_replay import build_report


REVISION = "b820f1fdf9bc63dcf5c50fe72fc564fe9b89b8a1"
START = 1_800_000_000_000
BAR = producer.BAR


def quote(decision_bar, bid, ask):
    return {
        "at": decision_bar + 1_000,
        "observedAt": decision_bar + 1_100,
        "bid": bid,
        "ask": ask,
    }


def producer_fixture(side="long", outage_retry=True, same_quote_partials=False):
    if side == "long":
        entry = quote(START, 100.00, 100.08)
        tp1 = quote(START + BAR, 101.20, 101.28)
        tp2 = quote(START + 2 * BAR, 102.20, 102.28)
        stop = quote(START + 3 * BAR, 101.10, 101.18)
    else:
        entry = quote(START, 99.92, 100.00)
        tp1 = quote(START + BAR, 98.72, 98.80)
        tp2 = quote(START + 2 * BAR, 97.72, 97.80)
        stop = quote(START + 3 * BAR, 98.82, 98.90)

    books = [entry]
    steps = [(side, START)]
    if same_quote_partials:
        same_quote_tp2 = quote(START + BAR,
                               102.20 if side == "long" else 97.72,
                               102.28 if side == "long" else 97.80)
        same_quote_stop = quote(START + 2 * BAR,
                                101.10 if side == "long" else 98.82,
                                101.18 if side == "long" else 98.90)
        books.extend([same_quote_tp2, same_quote_stop])
        steps.extend([(side, START + BAR), (side, START + 2 * BAR)])
    elif outage_retry:
        books.extend([OSError("offline"), tp1, tp2, stop])
        steps.extend([
            (side, START + BAR), (side, START + BAR),
            (side, START + 2 * BAR), (side, START + 3 * BAR),
        ])
    else:
        books.extend([tp1, tp2, stop])
        steps.extend([
            (side, START + BAR), (side, START + 2 * BAR),
            (side, START + 3 * BAR),
        ])

    bot = {}
    with patch.object(producer, "book", side_effect=books):
        for direction, stamp in steps:
            producer.daytrader(bot, direction, stamp)
    return {
        "asOf": steps[-1][1] + 1_200,
        "marketTrend": {"closedAt": steps[-1][1], "daytrader": bot},
    }


def paired(report, side):
    return report["bySide"][side]["paired"]


class BtcDaytraderDecisionQuoteReplayTests(unittest.TestCase):
    def test_real_producer_long_and_short_match_fills_and_reconcile_pnl(self):
        for side in ("long", "short"):
            with self.subTest(side=side):
                source = producer_fixture(side)
                bot = source["marketTrend"]["daytrader"]
                result = build_report(source, REVISION)
                self.assertEqual(paired(result, side), 1)
                self.assertEqual(result["referenceReconciliation"]["paired"], 1)
                self.assertEqual(result["referenceReconciliation"]["nonReproducibleReferenceCases"], 0)
                self.assertEqual(result["pairedExitSummary"]["tp1ReachedPairs"], 1)
                self.assertEqual(result["pairedExitSummary"]["genuinelyDifferentExitPairs"], 1)
                self.assertEqual(result["counts"]["unavailableDecisionQuotes"], 1)
                self.assertEqual(result["counts"]["decisionRetries"], 1)
                self.assertEqual(result["counts"]["matchedDecisionRows"], 4)
                recorded = sum(
                    Decimal(str(fill["pnlBeforeFundingUSDT"]))
                    for fill in bot["trades"][0]["fills"])
                self.assertEqual(
                    Decimal(result["pairedRealizedUSDTBeforeFunding"]["recordedReference"]),
                    recorded)
                self.assertAlmostEqual(
                    float(Decimal(result["bySide"][side]["referenceNetUSDT"]) - recorded),
                    0.0, places=8)
                self.assertAlmostEqual(
                    float(Decimal(result["pairedRealizedUSDTBeforeFunding"]
                                  ["referenceReconciliationDelta"])),
                    0.0, places=8)
                self.assertEqual(
                    [fill["reason"] for fill in result["cases"][0]["referenceFills"]],
                    ["tp1", "tp2", "stop"])

    def test_multiple_partial_fills_on_one_decision_book_are_supported(self):
        source = producer_fixture(same_quote_partials=True)
        result = build_report(source, REVISION)
        self.assertEqual(paired(result, "long"), 1)
        self.assertEqual(result["counts"]["multipleFillsOnOneDecision"], 1)
        self.assertEqual(
            [fill["reason"] for fill in result["cases"][0]["referenceFills"]],
            ["tp1", "tp2", "stop"])

    def test_timeout_only_pair_is_classified_separately(self):
        bot = {}
        start = START
        entry = quote(start, 100.00, 100.08)
        books = [entry]
        steps = [(start, "long")]
        for slot in range(1, 17):
            decision_bar = start + slot * BAR
            books.append(quote(decision_bar, 100.10, 100.18))
            steps.append((decision_bar, "long"))
        with patch.object(producer, "book", side_effect=books):
            for decision_bar, side in steps:
                producer.daytrader(bot, side, decision_bar)
        source = {"asOf": steps[-1][0] + 1_200,
                  "marketTrend": {"daytrader": bot}}

        result = build_report(source, REVISION)
        self.assertEqual(paired(result, "long"), 1)
        self.assertEqual(result["pairedExitSummary"]["comparableTimeoutOnlyPairs"], 1)
        self.assertEqual(result["pairedExitSummary"]["genuinelyDifferentExitPairs"], 0)
        self.assertEqual(result["cases"][0]["exitComparison"], "comparable_timeout_only")

    def test_outage_without_same_bar_retry_is_reported_as_covered_gap(self):
        bot = {}
        entry = quote(START, 100.00, 100.08)
        first_live = quote(START + 2 * BAR, 101.20, 101.28)
        second_live = quote(START + 3 * BAR, 102.20, 102.28)
        final = quote(START + 4 * BAR, 101.10, 101.18)
        steps = [
            (START, "long"), (START + BAR, "long"),
            (START + 2 * BAR, "long"), (START + 3 * BAR, "long"),
            (START + 4 * BAR, "long"),
        ]
        with patch.object(producer, "book",
                          side_effect=[entry, OSError("offline"), first_live, second_live, final]):
            for decision_bar, side in steps:
                producer.daytrader(bot, side, decision_bar)
        result = build_report({
            "asOf": steps[-1][0] + 1_200,
            "marketTrend": {"daytrader": bot},
        }, REVISION)
        self.assertEqual(paired(result, "long"), 1)
        self.assertEqual(result["counts"]["unavailableDecisionQuotes"], 1)
        self.assertEqual(result["counts"]["explicitMissedIntervalsDuringTrades"], 1)
        self.assertEqual(result["counts"]["uncoveredMissingQuoteSlots"], 0)

    def test_conflicting_book_at_same_observed_time_excludes_pair(self):
        source = producer_fixture(outage_retry=False)
        journal = source["marketTrend"]["daytrader"]["decisionQuoteJournal"]
        decision = next(row for row in journal["records"] if row.get("reason") == "tp1")
        conflicting = dict(decision)
        conflicting.update(
            id="conflicting-retry",
            attempt=2,
            retryOf=decision["id"],
            decision="hold",
            bid=decision["bid"] - 0.01,
            reason=None,
        )
        journal["records"].insert(journal["records"].index(decision) + 1, conflicting)
        journal["totalRecords"] += 1

        result = build_report(source, REVISION)
        self.assertEqual(paired(result, "long"), 0)
        self.assertEqual(result["counts"]["decisionEvidenceExclusions"]
                         ["conflicting_decision_quotes"], 1)

    def test_duplicate_entry_decision_is_excluded_as_ambiguous(self):
        source = producer_fixture(outage_retry=False)
        journal = source["marketTrend"]["daytrader"]["decisionQuoteJournal"]
        entry = dict(journal["records"][0])
        entry.update(
            id="duplicate-entry",
            attempt=2,
            retryOf=journal["records"][0]["id"],
            duplicateObservation=True,
            duplicateOf=journal["records"][0]["id"],
        )
        journal["records"].insert(1, entry)
        journal["totalRecords"] += 1

        result = build_report(source, REVISION)
        self.assertEqual(paired(result, "long"), 0)
        self.assertEqual(result["counts"]["decisionEvidenceExclusions"]
                         ["missing_or_ambiguous_entry_decision"], 1)
        self.assertEqual(result["bySide"]["long"]["archivedClosedTrades"], 1)

    def test_retained_journal_without_entry_is_marked_truncated_and_excluded(self):
        source = producer_fixture(outage_retry=False)
        journal = source["marketTrend"]["daytrader"]["decisionQuoteJournal"]
        journal["records"] = journal["records"][1:]
        journal["totalRecords"] += 1
        journal["droppedRecords"] = 1

        result = build_report(source, REVISION)
        self.assertTrue(result["decisionJournalCoverage"]["retentionComplete"] is False)
        self.assertEqual(paired(result, "long"), 0)
        self.assertEqual(result["counts"]["decisionEvidenceExcluded"], 1)

    def test_closed_trade_with_no_fill_path_is_excluded_as_incomplete(self):
        source = producer_fixture(outage_retry=False)
        source["marketTrend"]["daytrader"]["trades"][0]["fills"] = []

        result = build_report(source, REVISION)
        self.assertEqual(paired(result, "long"), 0)
        self.assertEqual(result["counts"]["incompleteFillPaths"], 1)

    def test_retry_records_must_remain_chronological(self):
        source = producer_fixture()
        journal = source["marketTrend"]["daytrader"]["decisionQuoteJournal"]
        journal["records"][1:3] = reversed(journal["records"][1:3])

        result = build_report(source, REVISION)
        self.assertEqual(paired(result, "long"), 0)
        self.assertIn("non_chronological_journal",
                      result["decisionJournalCoverage"]["issues"])

    def test_observed_quote_timestamps_must_not_move_backwards(self):
        source = producer_fixture()
        journal = source["marketTrend"]["daytrader"]["decisionQuoteJournal"]
        later = next(row for row in journal["records"] if row.get("reason") == "tp2")
        later["exchangeAt"] = START + BAR + 1_000
        later["observedAt"] = START + BAR + 1_050

        result = build_report(source, REVISION)
        self.assertEqual(paired(result, "long"), 0)
        self.assertIn("non_chronological_observed_quotes",
                      result["decisionJournalCoverage"]["issues"])

    def test_missing_journal_and_open_trade_are_explicit(self):
        no_journal = {"marketTrend": {"daytrader": {"trades": []}}}
        result = build_report(no_journal, REVISION)
        self.assertEqual(result["forwardStatus"]["state"], "no_journal_yet")
        self.assertIn("No decision quote journal", result["forwardStatus"]["message"])

        open_trade = {"marketTrend": {"daytrader": {
            "trades": [], "position": {"remaining": 1.0},
        }}}
        result = build_report(open_trade, REVISION)
        self.assertEqual(result["forwardStatus"]["state"], "no_journal_yet")
        self.assertIn("open trade is also present", result["forwardStatus"]["message"])
        self.assertEqual(result["counts"]["openPositionNotCompared"], 1)

        journal_only = {"marketTrend": {"daytrader": {
            "trades": [], "decisionQuoteJournal": {
                "version": 1, "retentionLimit": 512, "records": [],
                "totalRecords": 0, "droppedRecords": 0,
            },
        }}}
        result = build_report(journal_only, REVISION)
        self.assertEqual(result["forwardStatus"]["state"], "no_completed_forward_trade")
        self.assertIn("No completed forward trade", result["forwardStatus"]["message"])

    def test_scan_start_precedes_final_decision_receipt(self):
        source = producer_fixture()
        source["asOf"] = source["marketTrend"]["closedAt"] + 500
        result = build_report(source, REVISION)
        self.assertEqual(paired(result, "long"), 1)
        self.assertEqual(result["counts"]["decisionJournalIssues"], [])

    def test_legacy_closed_trade_is_not_a_completed_forward_trade(self):
        source = producer_fixture()
        journal = source["marketTrend"]["daytrader"]["decisionQuoteJournal"]
        journal.update(records=[], totalRecords=0, droppedRecords=0)
        result = build_report(source, REVISION)
        self.assertEqual(result["forwardStatus"]["state"], "no_completed_forward_trade")
        self.assertEqual(result["forwardStatus"]["closedWithRetainedEntry"], 0)

    def test_duplicate_archived_position_cannot_be_paired_twice(self):
        source = producer_fixture()
        bot = source["marketTrend"]["daytrader"]
        bot["trades"].append(dict(bot["trades"][0]))
        bot["closedCount"] = 2
        report = build_report(source, REVISION)
        self.assertEqual(paired(report, "long"), 0)
        self.assertEqual(report["counts"]["decisionEvidenceExclusions"]
                         ["duplicate_archived_position_identity"], 2)

    def test_invalid_records_are_reported_without_len_error(self):
        source = producer_fixture()
        source["marketTrend"]["daytrader"]["decisionQuoteJournal"]["records"] = None
        report = build_report(source, REVISION)
        self.assertIn("invalid_journal_records", report["counts"]["decisionJournalIssues"])
        self.assertEqual(report["quoteJournalRows"], 0)

    def test_truncated_first_retry_keeps_subsequent_complete_positions(self):
        source = producer_fixture()
        journal = source["marketTrend"]["daytrader"]["decisionQuoteJournal"]
        first = dict(journal["records"][0], id="older-retry",
                     decisionBar=START-BAR, retryOf="evicted-id", attempt=2,
                     quoteStatus="unavailable", decision="entry_unavailable",
                     positionId=None)
        journal["records"].insert(0, first)
        journal["totalRecords"] += 2
        journal["droppedRecords"] = 1
        self.assertEqual(paired(build_report(source, REVISION), "long"), 1)

    def test_revision_requires_a_full_commit_sha(self):
        with self.assertRaisesRegex(ValueError, "full lowercase 40-character"):
            build_report(producer_fixture(), "main")


if __name__ == "__main__":
    unittest.main()

