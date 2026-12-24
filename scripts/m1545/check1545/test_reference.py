import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from reference import notional  # noqa: E402


class NotionalTest(unittest.TestCase):
    def test_buy_numbers(self):
        self.assertEqual(notional("BUY", 2, 50.5), 101.0)
        self.assertIsInstance(notional("BUY", 2, 3), float)

    def test_buy_decimal_strings(self):
        self.assertAlmostEqual(notional("BUY", "0.5", "100.25"), 50.125)

    def test_non_buy_is_zero(self):
        for side in ("SELL", "", None, 1):
            self.assertEqual(notional(side, 1, 1), 0)

    def test_invalid_values_are_zero(self):
        for qty, px in ((0, 1), (1, 0), (-1, 1), (1, -1), (float("nan"), 1),
                        (1, float("inf")), ("abc", 1), (None, 1), (True, 1),
                        ("nan", 1), ("1e999", 1)):
            self.assertEqual(notional("BUY", qty, px), 0, (qty, px))

    def test_overflow_is_zero(self):
        self.assertEqual(notional("BUY", 1e200, 1e200), 0)


if __name__ == "__main__":
    unittest.main()
