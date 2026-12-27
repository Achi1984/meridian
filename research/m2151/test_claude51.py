import math
import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from claude51 import signal  # noqa: E402


class Trend51Test(unittest.TestCase):
    def test_flat(self):
        self.assertEqual(signal([100.0] * 21), (0.0, 0.0, 0.0))

    def test_monotone_up(self):
        q, total, vol = signal([100 + i for i in range(21)])
        self.assertAlmostEqual(q, 1.0)
        self.assertAlmostEqual(total, 0.2)
        self.assertGreater(vol, 0)

    def test_monotone_down(self):
        q, total, _ = signal([200 - i for i in range(21)])
        self.assertAlmostEqual(q, -1.0)
        self.assertAlmostEqual(total, -0.1)

    def test_constant_growth_zero_vol(self):
        q, total, vol = signal([1.01 ** i for i in range(21)])
        self.assertAlmostEqual(q, 1.0)
        self.assertAlmostEqual(total, 1.01 ** 20 - 1)
        self.assertAlmostEqual(vol, 0.0, places=12)

    def test_alternating(self):
        prices = [100.0 if i % 2 == 0 else 110.0 for i in range(21)]
        q, total, vol = signal(prices)
        self.assertAlmostEqual(q, 0.0, places=12)
        self.assertEqual(total, 0.0)
        r_up, r_dn = 0.1, 100 / 110 - 1
        mean = (10 * r_up + 10 * r_dn) / 20
        var = (10 * (r_up - mean) ** 2 + 10 * (r_dn - mean) ** 2) / 19
        self.assertAlmostEqual(vol, math.sqrt(var * 252))

    def test_accepts_tuple_and_ints(self):
        self.assertEqual(signal(tuple([5] * 21)), (0.0, 0.0, 0.0))

    def test_invalid(self):
        good = [100.0] * 21
        bad_inputs = [
            good[:20], good + [100.0], [], None, 5,
            [0.0] + good[1:], [-1.0] + good[1:],
            [float("nan")] + good[1:], [float("inf")] + good[1:],
            ["1"] * 21, [None] * 21, [True] * 21,
        ]
        for bad in bad_inputs:
            with self.subTest(bad=bad):
                with self.assertRaises(ValueError):
                    signal(bad)


if __name__ == "__main__":
    unittest.main()
