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

    def test_gap_does_not_shift_days(self):
        t = run(bars(skip=(10, 31)))
        self.assertEqual((t["status"], t["day"], t["gapDays"], t["fundingFinal"]), ("closed", 32, [10, 31], False))

    def test_stop_and_missing_entry_day(self):
        t = run(bars(spike_from=5))
        self.assertEqual((t["status"], t["move"]), ("stopped", -0.4))
        self.assertEqual(run(bars(skip=(2,)))["status"], "invalid")


if __name__ == "__main__":
    unittest.main()
