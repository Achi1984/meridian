import unittest
import short_compounder_forward_blocks as m

H, W = m.HOUR, m.WEEK
MON = m.week_start(1767571200000)


def trade(entry, exit_, c, f, cover=()):
    return {"entryBar": entry, "exitBar": exit_, "entry": 100 + entry % 7, "exit": 99,
            "unverifiedFundingHours": list(cover), "net": {"compound": c, "fixed": f}}


def journal(trades, start=MON, cursor=MON + 2 * W + 5 * H, closed=None, position=None):
    return {"start": start, "cursor": cursor, "bots": {"Short": {
        "trades": trades, "position": position,
        "compound": {"closed": len(trades) if closed is None else closed}}}}


# Pinned worked example: week0 +10/-4 (fixed +6/-2), week1 empty, week2 (ongoing) -3.
EXAMPLE = journal([
    trade(MON + H, MON + 5 * H, 10, 6),
    trade(MON + 24 * H, MON + 30 * H, -4, -2, [MON + 25 * H]),
    trade(MON + 2 * W + H, MON + 2 * W + 3 * H, -3, -1),
])


class ForwardBlocksTest(unittest.TestCase):
    def test_week_start_is_monday_utc(self):
        self.assertEqual(MON % W, 4 * m.DAY)  # epoch Thursday -> Monday offset
        self.assertEqual(m.week_start(MON + W - 1), MON)

    def test_worked_example(self):
        r = m.build_report(EXAMPLE)
        self.assertEqual(r["status"], "OK")
        w0, w1, w2 = r["weeks"]
        self.assertEqual((w0["trades"], w0["wins"], w0["losses"]), (2, 1, 1))
        self.assertEqual((w0["compoundNetUSDT"], w0["fixedNetUSDT"]), (6, 4))
        self.assertEqual(w0["bestWinnerShareOfGrossWins"], 1)
        self.assertEqual(w0["compoundNetExcludingBestWinnerUSDT"], -4)
        self.assertEqual(w0["fixedNetSameEntryExcludingBestWinnerUSDT"], -2)
        self.assertEqual(w0["unverifiedFundingTrades"], 1)
        self.assertEqual(w0["drawdownCompound"]["maxUSDT"], 4)
        self.assertEqual(w0["status"], "COMPLETE")
        self.assertEqual((w1["trades"], w1["status"]), (0, "COMPLETE"))
        self.assertEqual(w1["compoundNetUSDT"], 0)
        self.assertEqual((w2["status"], w2["partialCoverage"], w2["compoundNetUSDT"]), ("ONGOING", True, -3))
        self.assertIsNone(w2["bestWinnerShareOfGrossWins"])
        self.assertIn("undefined", w2["bestWinnerShareNote"])
        self.assertEqual((r["losingWeeks"], r["emptyWeeks"]), (1, 1))
        t = r["total"]
        self.assertEqual((t["compoundNetUSDT"], t["fixedNetUSDT"]), (3, 3))
        self.assertEqual(t["drawdownCompound"]["maxUSDT"], 7)
        self.assertAlmostEqual(t["drawdownCompound"]["maxFraction"], 7 / 1010, 6)
        self.assertIn("closed-trade", t["drawdownCompound"]["scope"])
        self.assertEqual(m.build_report(EXAMPLE), r)

    def test_missing_journal(self):
        for bad in ({}, {"bots": {}}, {"bots": {"Short": {}}, "start": 0, "cursor": H}, None):
            self.assertEqual(m.build_report(bad)["status"], "INSUFFICIENT")

    def test_truncated_journal_flagged(self):
        r = m.build_report(journal([trade(MON + H, MON + 2 * H, 1, 1)], closed=3))
        self.assertEqual(r["status"], "TRUNCATED")
        self.assertTrue(any("truncation" in i for i in r["issues"]))

    def test_empty_journal(self):
        r = m.build_report(journal([]))
        self.assertEqual(r["status"], "EMPTY")
        self.assertEqual(len(r["weeks"]), 3)
        self.assertEqual(r["total"]["trades"], 0)

    def test_duplicates_and_invalid_chronology(self):
        a = trade(MON + H, MON + 2 * H, 1, 1)
        rows = [a, dict(a), trade(MON + 5 * H, MON + 2 * H, 1, 1),
                trade(MON - W, MON - W + H, 5, 5), trade(MON + H, MON + 3 * H, float("nan"), 1)]
        r = m.build_report(journal(rows, closed=5))
        self.assertEqual(r["total"]["trades"], 1)
        self.assertEqual(r["duplicatesAndInvalid"], 4)

    def test_same_entry_with_conflicting_fills_is_excluded_in_both_orders(self):
        a = trade(MON + H, MON + 2 * H, 5, 5)
        b = trade(MON + H, MON + 3 * H, -2, -2)
        for rows in ([a, b], [b, a]):
            r = m.build_report(journal(rows))
            self.assertEqual((r["status"], r["total"]["trades"], r["duplicatesAndInvalid"]), ("PARTIAL", 0, 2))

    def test_invalid_containers(self):
        self.assertEqual(m.build_report({"bots": ["Short"]})["status"], "INSUFFICIENT")
        r = journal([])
        r["bots"]["Short"]["compound"] = "missing"
        self.assertEqual(m.build_report(r)["status"], "PARTIAL")

    def test_out_of_order_journal_is_sorted_and_flagged(self):
        rows = [trade(MON + 5 * H, MON + 9 * H, -2, -1), trade(MON + H, MON + 2 * H, 3, 1)]
        r = m.build_report(journal(rows))
        self.assertTrue(any("order" in i for i in r["issues"]))
        self.assertEqual(r["total"]["drawdownCompound"]["maxUSDT"], 2)

    def test_entry_week_attribution_across_boundary(self):
        r = m.build_report(journal([trade(MON + W - H, MON + W + H, 2, 1)]))
        self.assertEqual([w["trades"] for w in r["weeks"]], [1, 0, 0])

    def test_missing_funding_coverage_is_unverified(self):
        row = trade(MON + H, MON + 2 * H, 1, 1)
        del row["unverifiedFundingHours"]
        self.assertEqual(m.build_report(journal([row]))["total"]["unverifiedFundingTrades"], 1)


if __name__ == "__main__":
    unittest.main()
