import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from shortref import pnl  # noqa: E402


class ShortRef(unittest.TestCase):
    def test_flat_price_costs_only(self):
        r = pnl(1000, 100, 100, 7, 0, 10, [])
        qty = 1000 / (100 * 1.0007)
        self.assertAlmostEqual(r, -qty * 200 * 7 / 10000)

    def test_price_fall_profits(self):
        self.assertGreater(pnl(1000, 100, 90, 0, 0, 10, []), 99.99)
        self.assertAlmostEqual(pnl(1000, 100, 90, 0, 0, 10, []), 100.0)

    def test_funding_window_start_in_end_out(self):
        ev = [(0, 0.001, 100), (5, 0.001, 100), (10, 0.001, 100), (-1, 0.001, 100)]
        self.assertAlmostEqual(pnl(1000, 100, 100, 0, 0, 10, ev), 2.0)

    def test_negative_rate_costs_short(self):
        self.assertAlmostEqual(pnl(1000, 100, 100, 0, 0, 10, [(1, -0.001, 100)]), -1.0)

    def test_invalid(self):
        with self.assertRaises(ValueError):
            pnl(0, 100, 100, 7, 0, 10, [])


if __name__ == "__main__":
    unittest.main()
