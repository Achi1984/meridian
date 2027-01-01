import math
import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from atr import InsufficientHistoryError, InvalidOHLCError, atr14, true_ranges  # noqa: E402


def flat(n, price=100.0, rng=2.0):
    return [(price, price + rng / 2, price - rng / 2, price)] * n


class Atr14Test(unittest.TestCase):
    def test_constant_range(self):
        self.assertAlmostEqual(atr14(flat(15)), 2.0)

    def test_uses_only_last_14_true_ranges(self):
        old = [(100, 150, 50, 100)] + flat(1)
        self.assertAlmostEqual(atr14(old + flat(14)), 2.0)

    def test_gap_up_uses_previous_close(self):
        candles = flat(14) + [(110, 111, 109, 110)]
        trs = true_ranges(candles)
        self.assertAlmostEqual(trs[-1], 11.0)  # |111 - 100|
        self.assertAlmostEqual(atr14(candles), (13 * 2.0 + 11.0) / 14)

    def test_gap_down_uses_previous_close(self):
        candles = flat(14) + [(90, 91, 89, 90)]
        self.assertAlmostEqual(true_ranges(candles)[-1], 11.0)  # |89 - 100|

    def test_zero_range_candle(self):
        self.assertAlmostEqual(atr14([(5, 5, 5, 5)] * 15), 0.0)

    def test_missing_history(self):
        with self.assertRaises(InsufficientHistoryError):
            atr14(flat(14))
        with self.assertRaises(InsufficientHistoryError):
            atr14([])

    def test_invalid_ohlc(self):
        bad = [
            (10, 9, 11, 10),              # low > high
            (12, 11, 9, 10),              # open > high
            (10, 11, 9, 8),               # close < low
            (10, math.nan, 9, 10),
            (10, math.inf, 9, 10),
            (0, 11, 0, 5),                # nicht positiv
            (-1, 11, -2, 5),
            (10, 11, 9, None),
            (10, 11, 9, "10"),
            (10, 11, 9, True),
            (10, 11, 9),                  # falsche Länge
        ]
        for b in bad:
            with self.subTest(b=b), self.assertRaises(InvalidOHLCError):
                atr14(flat(14) + [b])

    def test_invalid_candle_in_old_history_rejected(self):
        with self.assertRaises(InvalidOHLCError):
            atr14([(10, 9, 11, 10)] + flat(15))

    def test_input_not_mutated(self):
        candles = flat(15)
        copy = list(candles)
        atr14(candles)
        self.assertEqual(candles, copy)


if __name__ == "__main__":
    unittest.main()
