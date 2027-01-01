import math
import sys
import unittest

from buy_ref import buy_share


class BuyShareTests(unittest.TestCase):
    def test_weighted_share_and_zero_volume_minutes(self):
        rows = [(0.0, 0.0)] * 13 + [(1.0, 1.0), (9.0, 0.0)]
        self.assertAlmostEqual(buy_share(rows), 0.1)
        self.assertEqual(buy_share([(2.0, 0.0)] * 15), 0.0)
        self.assertEqual(buy_share([(2.0, 2.0)] * 15), 1.0)

    def test_large_finite_volumes_do_not_overflow(self):
        self.assertEqual(buy_share([(sys.float_info.max, sys.float_info.max)] * 15), 1.0)

    def test_invalid_rows(self):
        valid = [(1.0, 0.5)] * 15
        for rows in (None, tuple(valid), valid[:-1], valid + [valid[0]],
                     [None] + valid[1:], [(1.0,)] + valid[1:],
                     [(1.0, 0.0, 0.0)] + valid[1:]):
            with self.subTest(rows=rows), self.assertRaises(ValueError):
                buy_share(rows)

    def test_invalid_volumes(self):
        valid = [(1.0, 0.5)] * 14
        for pair in ((-1.0, 0.0), (1.0, -0.1), (1.0, 1.1),
                     (0.0, 0.1), (math.inf, 0.0), (1.0, math.inf),
                     (math.nan, 0.0), (1.0, math.nan), (1, 0.5),
                     (1.0, True), ("1", 0.5)):
            with self.subTest(pair=pair), self.assertRaises(ValueError):
                buy_share([pair] + valid)
        with self.assertRaises(ValueError):
            buy_share([(0.0, 0.0)] * 15)


if __name__ == "__main__":
    unittest.main()
