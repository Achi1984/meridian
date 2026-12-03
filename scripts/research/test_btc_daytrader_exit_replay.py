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
    return {"at": stamp - 20, "observedAt": stamp, "bid": str(bid), "ask": str(ask)}


def trade(side="long", entry="100", entry_at=START + 100, fills=None):
    return {
        "side": side, "entry": entry, "observedAt": entry_at, "signalClose": START,
        "quantity": "1", "remaining": 0, "fills": fills or [],
    }


def archive(quotes, archived_trade, misses=None):
    journal = [{"quote": row} for row in quotes]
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
            quote(START + 16 * BAR_MS, "101.1", "101.2"),
        ]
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
                  quote(START + BAR_MS, "98.8", "98.9")]
        source = trade("short", "100.1", entry_at)
        fill = {
            "at": quotes[-1]["observedAt"], "price": "98.9", "fraction": "0.4",
            "reason": "tp1", "pnlBeforeFundingUSDT": "0.376352",
        }
        source["fills"] = [fill]
        report = build_report(archive(quotes, source), REVISION)
        self.assertEqual(report["counts"]["entrySideDifferences"], 1)
        self.assertEqual(report["bySide"]["short"]["paired"], 0)

        source["entry"] = "100"
        source["fills"] = [{
            "at": quotes[-1]["observedAt"], "price": "98.9", "fraction": "0.4",
            "reason": "tp1", "pnlBeforeFundingUSDT": "0.376352",
        }]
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
        missing = build_report(archive(quotes, trade()), REVISION)
        self.assertEqual(missing["counts"]["missingEntryQuotes"], 1)

        quotes = [quote(START + 50, "99.9", "100"),
                  quote(START + BAR_MS, "101", "101.1")]
        source = trade(fills=[{
            "at": START + BAR_MS, "price": "101", "fraction": "0.4",
            "reason": "timeout", "pnlBeforeFundingUSDT": "0",
        }])
        report = build_report(archive(quotes, source), REVISION)
        self.assertEqual(report["counts"]["nonReproducibleReferenceCases"], 1)
        self.assertEqual(report["bySide"]["long"]["paired"], 0)

    def test_exit_quote_side_mismatch_is_counted(self):
        quotes = [quote(START + 50, "99.9", "100"),
                  quote(START + BAR_MS, "101", "101.1")]
        source = trade(fills=[{
            "at": START + BAR_MS, "price": "101.1", "fraction": "0.4",
            "reason": "tp1", "pnlBeforeFundingUSDT": "0.4",
        }])
        report = build_report(archive(quotes, source), REVISION)
        self.assertEqual(report["counts"]["exitSideDifferences"], 1)
        self.assertEqual(report["counts"]["nonReproducibleReferenceCases"], 1)

    def test_revision_must_be_full_git_sha(self):
        with self.assertRaisesRegex(ValueError, "full lowercase 40-character"):
            build_report(archive([], trade()), "main")


if __name__ == "__main__":
    unittest.main()
