"""Synthetic checks for listing_forward.update_trade (no network)."""
import unittest
from unittest import mock

import listing_forward as L

BASE = 1798761600000  # 2027-01-01 UTC


def bars(skip=(), spike_from=None):
    return [(BASE + i * L.DAY, 100.0, 150.0 if spike_from is not None and i >= spike_from else 101.0, 99.0, 100.0 - i)
            for i in range(40) if i not in skip]


def run(b, fund=None):
    with mock.patch.object(L, "daily_dates", return_value=["x"] * 40), \
         mock.patch.object(L, "bars_for", return_value=b), mock.patch.object(L, "funding", return_value=fund):
        return L.update_trade({"symbol": "X", "listed": "2027-01-01", "error": "old"}, BASE + 50 * L.DAY)


class ListingForwardTests(unittest.TestCase):
    def test_closed_on_day_31_with_funding(self):
        t = run(bars(), fund=0.001)
        self.assertEqual((t["status"], t["day"], t["move"], t["gapDays"]), ("closed", 31, 0.31, []))
        self.assertAlmostEqual(t["netPctAccount"], 100 * (0.31 * L.FRAC - L.FRAC * L.COST + 0.001 * L.FRAC), places=4)
        self.assertNotIn("error", t)

    def test_gap_is_not_a_late_profit_or_a_late_stop(self):
        for skip, spike in [((10, 31), None), ((31,), 32), ((10,), 11)]:
            t = run(bars(skip=skip, spike_from=spike), fund=0)
            self.assertEqual((t["status"], t["gapDays"]), ("invalid", list(skip)))
            self.assertNotIn("netPctAccount", t)
            self.assertEqual(L.summarize([t])["closed"], 0)

    def test_gap_after_stop_does_not_invalidate_trade(self):
        t = run(bars(skip=(10,), spike_from=5), fund=0)
        self.assertEqual((t["status"], t["day"], t["gapDays"]), ("stopped", 5, []))

    def test_stale_data_is_not_proof_of_delisting(self):
        self.assertEqual(run(bars()[:8], fund=0)["status"], "invalid")

    def test_repair_recalculates_an_old_final_with_gap(self):
        t = dict(symbol="X", listed="2027-01-01", status="closed", gapDays=[10],
                 fundingFinal=True, netPctAccount=0.4764)
        with mock.patch.object(L, "daily_dates", return_value=["x"]), \
             mock.patch.object(L, "bars_for", side_effect=[bars(skip=(10,)), bars(spike_from=10)]), \
             mock.patch.object(L, "funding", return_value=0):
            L.update_trade(t, BASE + 50 * L.DAY)
            self.assertNotIn("netPctAccount", t)
            L.update_trade(t, BASE + 50 * L.DAY)
            self.assertEqual((t["status"], t["day"]), ("stopped", 10))
            self.assertAlmostEqual(t["netPctAccount"], -0.6036)

    def test_pending_stop_survives_archive_outage(self):
        t = run(bars(spike_from=5))
        with mock.patch.object(L, "daily_dates", side_effect=AssertionError("unexpected price refresh")) as prices, \
             mock.patch.object(L, "funding", side_effect=[None, 0.001]):
            L.update_trade(t, BASE + 6 * L.DAY)
            self.assertEqual((t["status"], t["netPctAccount"]), ("stopped", -0.6036))
            L.update_trade(t, BASE + 35 * L.DAY)
            self.assertTrue(t["fundingFinal"])
            self.assertAlmostEqual(t["netPctAccount"], -0.6021)
            prices.assert_not_called()

    def test_stop_funding_reprices_legacy_and_ignores_later_payments(self):
        day = BASE + 5 * L.DAY
        payments = [[str(day + h * 3600000), "8", str(rate)]
                    for h, rate in [(0, .001), (8, .002), (16, .003)]]
        payments = [[str(day - h * 3600000), "8", "0"] for h in range(72, 0, -8)] + payments
        minutes = [[str(day + i * L.MINUTE), "100", "110", "99", "100"] for i in range(361)]
        minutes[-1][2] = "150"
        t = run(bars(spike_from=5), fund=.006)
        t.pop("fundingRule")
        with mock.patch.object(L, "zip_rows", side_effect=[payments, minutes]) as fetch:
            L.update_trade(t, BASE + 50 * L.DAY)
            self.assertIn("/1m/X-1m-2027-01-06.zip", fetch.call_args.args[0])
            self.assertTrue(t["fundingFinal"])
            self.assertAlmostEqual(t["fundingPctNotional"], .1)
            self.assertAlmostEqual(t["netPctAccount"], -.6021)
            L.update_trade(t, BASE + 51 * L.DAY)
            self.assertEqual(fetch.call_count, 2)
        with mock.patch.object(L, "zip_rows", return_value=payments):
            self.assertAlmostEqual(L.funding("X", BASE + 2 * L.DAY, day), .006)

    def test_ambiguous_stops_and_broken_archives_clear_legacy_funding(self):
        day = BASE + 5 * L.DAY
        payments = [[str(day), "8", ".001"]]
        first = [str(day), "100", "101", "99", "100"]
        hit = [str(day + L.MINUTE), "100", "150", "99", "100"]
        for rows in [[], [first], [hit], [first, first, hit], [[str(day), "100", "150", "99", "100"]],
                     [[str(day), "bad"]]]:
            with self.subTest(rows=rows), mock.patch.object(L, "zip_rows", side_effect=[payments, rows]):
                t = run(bars(spike_from=5), fund=.006)
                t.pop("fundingRule")
                L.update_trade(t, BASE + 50 * L.DAY)
                self.assertEqual((t["status"], t["fundingFinal"], t["netPctAccount"]),
                                 ("stopped", False, -.6036))
                self.assertIsNone(t["fundingPctNotional"])
                self.assertEqual(L.summarize([t])["fundingPending"], 1)

    def test_missing_intraday_event(self):
        rows = [[str(BASE + h * 3600000), "8", ".001"] for h in (0, 16)]
        with mock.patch.object(L, "zip_rows", return_value=rows), mock.patch.object(
                L, "first_stop_minute", return_value=BASE + 10 * 3600000):
            self.assertIsNone(L.funding("X", BASE, BASE, stop=140, exit_price=140))
            self.assertIsNone(L.funding("X", BASE, BASE))

    def test_stop_and_missing_entry_day(self):
        t = run(bars(spike_from=5))
        self.assertEqual((t["status"], t["move"]), ("stopped", -0.4))
        self.assertEqual(run(bars(skip=(2,)))["status"], "invalid")


if __name__ == "__main__":
    unittest.main()
