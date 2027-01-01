import math
import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from legs_ref import legs


class LegsTest(unittest.TestCase):
    def test_basic(self):
        p, fi, fo, fu = legs(100, 110, 1000, 0.5, 5, 10)
        self.assertAlmostEqual(p, 100.0)
        self.assertAlmostEqual(fi, -0.5)
        self.assertAlmostEqual(fo, -1.1)
        self.assertAlmostEqual(fu, -5.0)

    def test_loss_and_received_funding(self):
        p, _, _, fu = legs(100, 90, 500, -0.2, 0, 0)
        self.assertAlmostEqual(p, -50.0)
        self.assertAlmostEqual(fu, 1.0)

    def test_zero_notional(self):
        self.assertEqual(legs(1, 2, 0, 1, 5, 5), (0.0, 0.0, 0.0, 0.0))

    def test_signs_and_finite(self):
        r = legs(3, 3, 10, 0, 1, 1)
        self.assertTrue(all(isinstance(x, float) and math.isfinite(x) for x in r))
        self.assertLessEqual(r[1], 0)
        self.assertLessEqual(r[2], 0)

    def test_invalid(self):
        for args in [(0, 1, 1, 0, 0, 0), (1, -1, 1, 0, 0, 0), (1, 1, -1, 0, 0, 0),
                     (1, 1, 1, 0, -1, 0), (1, 1, 1, 0, 0, -1),
                     (1, 1, 1, float("nan"), 0, 0), (1, float("inf"), 1, 0, 0, 0),
                     (1e-320, 1e300, 1e300, 0, 0, 0)]:
            with self.assertRaises(ValueError):
                legs(*args)


if __name__ == "__main__":
    unittest.main()
