import unittest
from math import nan

from pnl300_ref import net


class NetReturnTests(unittest.TestCase):
    def test_long_includes_funding_through_exit(self):
        result = net(100, 110, 1, [(105, 0.01), (110, -0.002)], 0)
        expected = (2 / 3) * (0.1 - 0.01 * 1.05 + 0.002 * 1.1)
        self.assertAlmostEqual(result, expected)

    def test_short_receives_positive_funding(self):
        result = net(100, 90, -1, [(95, 0.01)], 0)
        expected = (2 / 3) * (0.1 + 0.01 * 0.95)
        self.assertAlmostEqual(result, expected)

    def test_short_pays_negative_funding(self):
        result = net(100, 90, -1, [(95, -0.01)], 0)
        expected = (2 / 3) * (0.1 - 0.01 * 0.95)
        self.assertAlmostEqual(result, expected)

    def test_costs_apply_to_entry_and_exit_turnover(self):
        result = net(100, 120, 1, [], 10)
        expected = (2 / 3) * (0.2 - 10 / 10_000 * (1 + 1.2))
        self.assertAlmostEqual(result, expected)

    def test_short_costs_use_the_same_entry_and_exit_turnover(self):
        result = net(100, 90, -1, [], 10)
        expected = (2 / 3) * (0.1 - 10 / 10_000 * (1 + 0.9))
        self.assertAlmostEqual(result, expected)

    def test_invalid_prices_direction_and_costs_are_rejected(self):
        with self.assertRaises(ValueError):
            net(0, 100, 1, [], 0)
        with self.assertRaises(ValueError):
            net(nan, 100, 1, [], 0)
        with self.assertRaises(ValueError):
            net(100, 100, 0, [], 0)
        with self.assertRaises(ValueError):
            net(100, 100, 1, [], -1)
        with self.assertRaises(ValueError):
            net(100, 100, 1, [], nan)
        with self.assertRaises(ValueError):
            net(100, 100, 1, [(0, 0.01)], 0)
        with self.assertRaises(ValueError):
            net(100, 100, 1, [(100, nan)], 0)


if __name__ == "__main__":
    unittest.main()
