import unittest
from unittest.mock import patch

import short_radar as radar


BASE = 1_800_000_000_000
BAR = radar.BAR


def quote(decision_bar, bid, ask, offset=1000):
    return dict(at=decision_bar+offset, observedAt=decision_bar+offset+100, bid=bid, ask=ask)


class DaytraderQuoteJournalTest(unittest.TestCase):
    def golden_run(self, side):
        if side == "long":
            entry = quote(BASE, 100.00, 100.08)
            targets = [quote(BASE+BAR, 101.20, 101.28),
                       quote(BASE+2*BAR, 102.20, 102.28),
                       quote(BASE+3*BAR, 101.10, 101.18)]
            expected_pnl = 1.2277777777777799
        else:
            entry = quote(BASE, 99.92, 100.00)
            targets = [quote(BASE+BAR, 98.72, 98.80),
                       quote(BASE+2*BAR, 97.72, 97.80),
                       quote(BASE+3*BAR, 98.82, 98.90)]
            expected_pnl = 1.2322257806245016
        level = dict(ts=targets[-1]["at"], bids=[[targets[-1]["bid"], "0.5"]],
                     asks=[[targets[-1]["ask"], "1.25"]])
        with patch.object(radar.time, "time", return_value=targets[-1]["observedAt"] / 1000):
            targets[-1] = radar.book_from_row(level, BASE+3*BAR)
        bot = {}
        with patch.object(radar, "book", side_effect=[entry, OSError("offline"), *targets]) as request:
            radar.daytrader(bot, side, BASE)
            radar.daytrader(bot, side, BASE+BAR)
            self.assertEqual(bot["quoteStatus"], "unavailable")
            self.assertEqual(bot["position"]["fills"], [])
            self.assertEqual(bot["realizedBeforeFundingUSDT"], 0)

            radar.daytrader(bot, side, BASE+BAR)
            self.assertEqual([fill["reason"] for fill in bot["position"]["fills"]], ["tp1"])
            self.assertEqual(bot["decisionQuoteJournal"]["records"][-1]["attempt"], 2)
            self.assertEqual(bot["decisionQuoteJournal"]["records"][-1]["retryOf"],
                             bot["decisionQuoteJournal"]["records"][-2]["id"])

            # A legacy persisted Daytrader state has no quote journal; do not infer its history.
            del bot["decisionQuoteJournal"]
            radar.daytrader(bot, side, BASE+2*BAR)
            radar.daytrader(bot, side, BASE+3*BAR)

        self.assertEqual(request.call_count, 5)
        trade = bot["trades"][-1]
        self.assertEqual([fill["reason"] for fill in trade["fills"]], ["tp1", "tp2", "stop"])
        self.assertEqual([fill["price"] for fill in trade["fills"]],
                         [targets[0]["bid"] if side == "long" else targets[0]["ask"],
                          targets[1]["bid"] if side == "long" else targets[1]["ask"],
                          targets[2]["bid"] if side == "long" else targets[2]["ask"]])
        self.assertEqual([fill["fraction"] for fill in trade["fills"]], [0.4, 0.3, 0.3])
        self.assertAlmostEqual(bot["realizedBeforeFundingUSDT"], expected_pnl, places=12)
        self.assertEqual(bot["decisionQuoteJournal"]["migratedFrom"], "legacy_daytrader_state")
        self.assertEqual(len(bot["decisionQuoteJournal"]["records"]), 2)
        stop = trade["fills"][-1]["stopQuote"]
        side_key = "bid" if side == "long" else "ask"
        self.assertEqual(stop["executableSide"], side_key)
        self.assertEqual(stop["bestLevelContracts"], targets[-1][side_key+"SizeContracts"])
        self.assertAlmostEqual(stop["remainingBTC"], trade["quantity"] * 0.3)
        self.assertEqual(stop["decisionBar"], BASE+3*BAR)
        return bot

    def test_long_golden_fills_and_pnl_survive_outage_and_migration(self):
        bot = self.golden_run("long")
        record = bot["decisionQuoteJournal"]["records"][0]
        self.assertEqual(record["decision"], "partial_exit")
        self.assertEqual((record["exchange"], record["instrument"]), ("OKX", "BTC-USDT-SWAP"))
        self.assertEqual(record["quoteStatus"], "available")
        self.assertEqual((record["exchangeAt"], record["observedAt"], record["bid"], record["ask"]),
                         (BASE+2*BAR+1000, BASE+2*BAR+1100, 102.2, 102.28))
        self.assertTrue(record["positionId"])

    def test_short_golden_fills_and_pnl_survive_outage_and_migration(self):
        bot = self.golden_run("short")
        self.assertEqual(bot["trades"][-1]["side"], "short")
        self.assertEqual(bot["closedCount"], 1)

    def test_journal_marks_duplicate_observations_gaps_and_bounded_retention(self):
        bot = {}
        repeated = quote(BASE, 100.0, 100.08)
        with patch.object(radar, "DAY_QUOTE_JOURNAL_LIMIT", 2), \
             patch.object(radar, "book", side_effect=[
                 repeated, repeated,
                 quote(BASE+3*BAR, 100.0, 100.08),
                 quote(BASE+4*BAR, 100.0, 100.08)]):
            radar.daytrader(bot, "long", BASE)
            radar.daytrader(bot, "long", BASE)
            radar.daytrader(bot, "long", BASE+3*BAR)
            radar.daytrader(bot, "long", BASE+4*BAR)

        journal = bot["decisionQuoteJournal"]
        self.assertEqual(journal["version"], 1)
        self.assertEqual(journal["retentionLimit"], 2)
        self.assertEqual(journal["totalRecords"], 4)
        self.assertEqual(journal["droppedRecords"], 2)
        self.assertEqual(journal["duplicateObservations"], 1)
        self.assertEqual(journal["retries"], 1)
        self.assertEqual(len(journal["records"]), 2)
        self.assertEqual(journal["records"][0]["gapBefore"]["missedBars"], 2)
        self.assertEqual(journal["records"][1]["gapBefore"], None)

    def test_unavailable_quote_is_recorded_without_inventing_a_book(self):
        bot = {}
        with patch.object(radar, "book", side_effect=TimeoutError):
            radar.daytrader(bot, "short", BASE)
        record = bot["decisionQuoteJournal"]["records"][0]
        self.assertEqual(record["quoteStatus"], "unavailable")
        self.assertEqual(record["decision"], "entry_unavailable")
        self.assertEqual(record["errorType"], "TimeoutError")
        self.assertNotIn("bid", record)
        self.assertNotIn("ask", record)
        self.assertIsNone(record["positionId"])

    def test_corrupt_counters_recover_the_total_and_dropped_invariant(self):
        for invalid_key, invalid_value, valid_key, valid_value, expected in (
                ("totalRecords", "bad", "droppedRecords", 7, (9, 7)),
                ("droppedRecords", "bad", "totalRecords", 10, (11, 9))):
            with self.subTest(invalid_key=invalid_key):
                bot = {}
                with patch.object(radar, "book", side_effect=[
                        quote(BASE, 100.0, 100.08), quote(BASE, 100.0, 100.08)]):
                    radar.daytrader(bot, "long", BASE)
                    journal = bot["decisionQuoteJournal"]
                    journal[invalid_key] = invalid_value
                    journal[valid_key] = valid_value
                    journal["retentionLimit"] = 100_000
                    radar.daytrader(bot, "long", BASE)

                journal = bot["decisionQuoteJournal"]
                self.assertEqual((journal["totalRecords"], journal["droppedRecords"]), expected)
                self.assertEqual(journal["totalRecords"]-len(journal["records"]),
                                 journal["droppedRecords"])
                self.assertEqual(journal["retentionLimit"], radar.DAY_QUOTE_JOURNAL_LIMIT)


if __name__ == "__main__":
    unittest.main()
