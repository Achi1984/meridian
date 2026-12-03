import unittest
from decimal import Decimal

from btc_daytrader_exit_replay import (
    BAR_MS,
    _simulate,
    _valid_trade,
    build_report,
)


REVISION = "b820f1fdf9bc63dcf5c50fe72fc564fe9b89b8a1"
START = 1_800_000_000_000


def quote(stamp, bid, ask):
    return {"at": stamp - 20, "observedAt": stamp, "close": stamp // BAR_MS * BAR_MS,
            "bid": str(bid), "ask": str(ask)}


def trade(side="long", entry="100", entry_at=START + 100, fills=None):
    return {
        "side": side, "entry": entry, "observedAt": entry_at, "signalClose": START,
        "quantity": "1", "remaining": 0, "fills": fills or [],
    }


def archive(quotes, archived_trade, misses=None):
    journal = [{"close": row["close"], "quote": row} for row in quotes]
    journal.extend({"status": "missed", "first": first, "last": last}
                   for first, last in (misses or []))
    return {
        "asOf": quotes[-1]["observedAt"] if quotes else START,
        "marketTrend": {
            "entryComparison": {"journal": journal},
            "daytrader": {"closedCount": 1, "trades": [archived_trade]},
        },
    }


def decimal_fill(fill):
    return {key: (str(value) if isinstance(value, Decimal) else value)
            for key, value in fill.items()}


class BtcDaytraderExitReplayTests(unittest.TestCase):
    def test_reference_is_reproduced_and_full_at_tp1_uses_same_entry(self):
        entry_at = START + 100
        quotes = [
            quote(START + 50, "99.9", "100"),
            quote(START + BAR_MS, "101", "101.1"),
            quote(START + 2 * BAR_MS, "102", "102.1"),
        ] + [quote(START + n * BAR_MS, "101.1", "101.2")
             for n in range(3, 16)] + [quote(START + 16 * BAR_MS + 100, "101.1", "101.2")]
        source = trade(entry_at=entry_at)
        expected = _simulate(_valid_trade(source), [
            {"observedAt": q["observedAt"], "bid": Decimal(q["bid"]), "ask": Decimal(q["ask"])}
            for q in quotes
        ], variant=False)
        source["fills"] = [decimal_fill(fill) for fill in expected]

        report = build_report(archive(quotes, source), REVISION)
        self.assertEqual(report["bySide"]["long"]["paired"], 1)
        self.assertEqual(report["bySide"]["short"]["paired"], 0)
        self.assertEqual(report["cases"][0]["referenceFills"][0]["fraction"], "0.4")
        self.assertEqual(report["cases"][0]["referenceFills"][1]["fraction"], "0.3")
        self.assertEqual(report["cases"][0]["fullAtTP1Fills"][0]["fraction"], "1")
        self.assertEqual(report["cases"][0]["fullAtTP1Fills"][0]["reason"], "tp1_full")
        self.assertEqual(report["counts"]["nonReproducibleReferenceCases"], 0)

    def test_short_uses_bid_for_entry_and_ask_for_exit(self):
        entry_at = START + 100
        quotes = [quote(START + 50, "100", "100.1"),
                  quote(START + BAR_MS, "98.8", "98.9"),
                  quote(START + 2 * BAR_MS, "99.9", "100")]
        source = trade("short", "100.1", entry_at)
        fills = [{
            "at": quotes[1]["observedAt"], "price": "98.9", "fraction": "0.4",
            "reason": "tp1", "pnlBeforeFundingUSDT": "0.376352",
        }, {
            "at": quotes[-1]["observedAt"], "price": "100", "fraction": "0.6",
            "reason": "stop", "pnlBeforeFundingUSDT": "-0.096",
        }]
        source["fills"] = fills
        report = build_report(archive(quotes, source), REVISION)
        self.assertEqual(report["counts"]["entrySideDifferences"], 1)
        self.assertEqual(report["bySide"]["short"]["paired"], 0)

        source["entry"] = "100"
        source["fills"] = fills
        report = build_report(archive(quotes, source), REVISION)
        self.assertEqual(report["bySide"]["short"]["paired"], 1)
        self.assertEqual(report["cases"][0]["fullAtTP1Fills"][0]["price"], "98.9")

    def test_stop_precedes_target_and_timeout(self):
        entry_at = START + 100
        quotes = [quote(START + 50, "99.9", "100"),
                  quote(START + BAR_MS, "98.9", "99")]
        source = trade(entry_at=entry_at)
        simulated = _simulate(_valid_trade(source), [
            {"observedAt": q["observedAt"], "bid": Decimal(q["bid"]), "ask": Decimal(q["ask"])}
            for q in quotes
        ], variant=False)
        self.assertEqual(len(simulated), 1)
        self.assertEqual(simulated[0]["reason"], "stop")
        self.assertEqual(simulated[0]["fraction"], Decimal(1))

    def test_recorded_missed_scan_accounts_for_gap_without_interpolation(self):
        entry_at = START + 100
        quotes = [quote(START + 50, "99.9", "100"),
                  quote(START + 2 * BAR_MS, "99", "99.1")]
        source = trade(entry_at=entry_at)
        simulated = _simulate(_valid_trade(source), [
            {"observedAt": q["observedAt"], "bid": Decimal(q["bid"]), "ask": Decimal(q["ask"])}
            for q in quotes
        ], variant=False)
        source["fills"] = [decimal_fill(fill) for fill in simulated]
        marked = archive(quotes, source, [(START + BAR_MS, START + BAR_MS)])
        report = build_report(marked, REVISION)
        self.assertEqual(report["counts"]["quoteGapIntervals"], 1)
        self.assertEqual(report["counts"]["explicitMissedIntervalsDuringTrades"], 1)
        self.assertEqual(report["bySide"]["long"]["paired"], 1)

        unmarked = build_report(archive(quotes, source), REVISION)
        self.assertEqual(unmarked["counts"]["unexplainedQuoteGapCases"], 1)
        self.assertEqual(unmarked["bySide"]["long"]["paired"], 0)

    def test_missing_entry_quote_and_nonreproducible_fill_are_separate(self):
        quotes = [quote(START + BAR_MS, "99.9", "100")]
        missing_trade = trade(fills=[{
            "at": START + BAR_MS, "price": "99.9", "fraction": "1",
            "reason": "timeout", "pnlBeforeFundingUSDT": "-0.25992",
        }])
        missing = build_report(archive(quotes, missing_trade), REVISION)
        self.assertEqual(missing["counts"]["missingEntryQuotes"], 1)

        quotes = [quote(START + 50, "99.9", "100"),
                  quote(START + BAR_MS, "98.9", "99")]
        source = trade(fills=[{
            "at": START + BAR_MS, "price": "98.9", "fraction": "1",
            "reason": "timeout", "pnlBeforeFundingUSDT": "-1.25912",
        }])
        report = build_report(archive(quotes, source), REVISION)
        self.assertEqual(report["counts"]["nonReproducibleReferenceCases"], 1)
        self.assertEqual(report["bySide"]["long"]["paired"], 0)

    def test_exit_quote_side_mismatch_is_counted(self):
        quotes = [quote(START + 50, "99.9", "100"),
                  quote(START + BAR_MS, "98.9", "99")]
        source = trade(fills=[{
            "at": START + BAR_MS, "price": "99", "fraction": "1",
            "reason": "stop", "pnlBeforeFundingUSDT": "-1.1592",
        }])
        report = build_report(archive(quotes, source), REVISION)
        self.assertEqual(report["counts"]["exitSideDifferences"], 1)
        self.assertEqual(report["counts"]["nonReproducibleReferenceCases"], 1)

    def test_fill_before_only_exit_quote_is_future_evidence_and_never_pairs(self):
        quotes = [quote(START + 50, "99.9", "100"),
                  quote(START + BAR_MS, "98.9", "99")]
        source = trade(fills=[{
            "at": START + BAR_MS - 100, "price": "98.9", "fraction": "1",
            "reason": "stop", "pnlBeforeFundingUSDT": "-1.25912",
        }])
        report = build_report(archive(quotes, source), REVISION)
        self.assertEqual(report["counts"]["futureFillQuotes"], 1)
        self.assertEqual(report["counts"]["missingFillQuotes"], 0)
        self.assertEqual(report["bySide"]["long"]["paired"], 0)
        self.assertEqual(report["bySide"]["long"]["excluded"], 1)

    def test_exit_quote_outside_matching_window_is_missing_and_never_pairs(self):
        quotes = [quote(START + 50, "99.9", "100"),
                  quote(START + BAR_MS, "98.9", "99")]
        source = trade(fills=[{
            "at": START + BAR_MS + 5_000, "price": "98.9", "fraction": "1",
            "reason": "stop", "pnlBeforeFundingUSDT": "-1.25912",
        }])
        report = build_report(archive(quotes, source), REVISION)
        self.assertEqual(report["counts"]["missingFillQuotes"], 1)
        self.assertEqual(report["bySide"]["long"]["paired"], 0)

    def test_conflicting_exit_quotes_never_pair(self):
        exit_quote = quote(START + BAR_MS, "98.9", "99")
        conflicting = {**exit_quote, "bid": "98.8"}
        quotes = [quote(START + 50, "99.9", "100"), exit_quote, conflicting]
        source = trade(fills=[{
            "at": exit_quote["observedAt"], "price": "98.9", "fraction": "1",
            "reason": "stop", "pnlBeforeFundingUSDT": "-1.25912",
        }])
        report = build_report(archive(quotes, source), REVISION)
        self.assertEqual(report["counts"]["conflictingFillQuotes"], 1)
        self.assertEqual(report["bySide"]["long"]["paired"], 0)

    def test_conflicting_intermediate_quote_excludes_both_orders(self):
        decisions = [quote(START + BAR_MS, "100", "100.1"),
                     quote(START + BAR_MS, "98.8", "98.9")]
        position = trade(fills=[{"at": START + 2 * BAR_MS, "price": "98.9",
                                 "fraction": "1", "reason": "stop",
                                 "pnlBeforeFundingUSDT": "-1.25912"}])
        for order in (decisions, decisions[::-1]):
            quotes = [quote(START + 50, "99.9", "100"), *order,
                      quote(START + 2 * BAR_MS, "98.9", "99")]
            report = build_report(archive(quotes, position), REVISION)
            self.assertEqual(report["bySide"]["long"]["paired"], 0)

    def test_closed_trade_requires_complete_archived_fill_fractions(self):
        quotes = [quote(START + 50, "99.9", "100")]
        for fills in ([], [{
                "at": START + 50, "price": "99.9", "fraction": "0.4",
                "reason": "stop", "pnlBeforeFundingUSDT": "-0.4",
        }], [{
                "at": START + 50, "price": "99.9", "fraction": "-1",
                "reason": "stop", "pnlBeforeFundingUSDT": "-0.4",
        }], [{
                "at": START + 50, "price": "99.9", "fraction": "NaN",
                "reason": "stop", "pnlBeforeFundingUSDT": "-0.4",
        }]):
            report = build_report(archive(quotes, trade(fills=fills)), REVISION)
            self.assertEqual(report["counts"]["incompleteFillPaths"], 1)
            self.assertEqual(report["bySide"]["long"]["paired"], 0)

    def test_replay_fill_path_must_close_full_position(self):
        exit_quote = quote(START + BAR_MS, "101", "101.1")
        source = trade(fills=[{
            "at": exit_quote["observedAt"], "price": "101", "fraction": "1",
            "reason": "tp1", "pnlBeforeFundingUSDT": "0.8988",
        }])
        report = build_report(archive([quote(START + 50, "99.9", "100"), exit_quote],
                                      source), REVISION)
        self.assertEqual(report["counts"]["incompleteFillPaths"], 1)
        self.assertEqual(report["bySide"]["long"]["paired"], 0)
        self.assertEqual(report["cases"][0]["status"], "incomplete_replay_fill_path")

    def test_gap_requires_each_missing_slot_to_be_marked(self):
        quotes = [quote(START + 50, "99.9", "100"),
                  quote(START + 3 * BAR_MS + 50, "98.9", "99")]
        source = trade(fills=[{
            "at": quotes[-1]["observedAt"], "price": "98.9", "fraction": "1",
            "reason": "stop", "pnlBeforeFundingUSDT": "-1.25912",
        }])
        report = build_report(archive(
            quotes, source, [(START + BAR_MS, START + BAR_MS)]), REVISION)
        self.assertEqual(report["counts"]["explicitMissedIntervalsDuringTrades"], 1)
        self.assertEqual(report["counts"]["uncoveredMissingQuoteSlots"], 1)
        self.assertEqual(report["counts"]["unexplainedQuoteGapCases"], 1)
        self.assertEqual(report["bySide"]["long"]["paired"], 0)
        self.assertEqual(report["byTradingDay"]["2027-01-15"]["long"]["excluded"], 1)

        fully_marked = build_report(archive(
            quotes, source, [(START + BAR_MS, START + 2 * BAR_MS)]), REVISION)
        self.assertEqual(fully_marked["counts"]["uncoveredMissingQuoteSlots"], 0)
        self.assertEqual(fully_marked["bySide"]["long"]["paired"], 1)

    def test_missing_slot_is_checked_even_when_quote_gap_is_under_threshold(self):
        quotes = [quote(START + BAR_MS - 1, "99.9", "100"),
                  quote(START + 2 * BAR_MS, "98.9", "99")]
        source = trade(entry_at=START + BAR_MS + 100, fills=[{
            "at": quotes[-1]["observedAt"], "price": "98.9", "fraction": "1",
            "reason": "stop", "pnlBeforeFundingUSDT": "-1.25912",
        }])
        report = build_report(archive(quotes, source), REVISION)
        self.assertEqual(report["counts"]["quoteGapIntervals"], 0)
        self.assertEqual(report["counts"]["uncoveredMissingQuoteSlots"], 1)
        self.assertEqual(report["bySide"]["long"]["paired"], 0)

        marked = build_report(archive(
            quotes, source, [(START + BAR_MS, START + BAR_MS)]), REVISION)
        self.assertEqual(marked["counts"]["uncoveredMissingQuoteSlots"], 0)
        self.assertEqual(marked["bySide"]["long"]["paired"], 1)

    def test_report_groups_paired_and_excluded_counts_by_utc_day_and_side(self):
        quotes = [quote(START + 50, "99.9", "100"),
                  quote(START + BAR_MS, "98.9", "99")]
        valid = trade(fills=[{
            "at": quotes[-1]["observedAt"], "price": "98.9", "fraction": "1",
            "reason": "stop", "pnlBeforeFundingUSDT": "-1.25912",
        }])
        report = build_report(archive(quotes, valid), REVISION)
        day = report["byTradingDay"]["2027-01-15"]["long"]
        self.assertEqual(day["paired"], 1)
        self.assertEqual(day["excluded"], 0)
        self.assertEqual(day["differenceUSDT"], "0")

    def test_revision_must_be_full_git_sha(self):
        with self.assertRaisesRegex(ValueError, "full lowercase 40-character"):
            build_report(archive([], trade()), "main")


if __name__ == "__main__":
    unittest.main()
