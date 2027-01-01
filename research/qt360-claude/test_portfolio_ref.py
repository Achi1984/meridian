import math
import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from portfolio_ref import fraction


class FractionTest(unittest.TestCase):
    def test_too_few_baskets(self):
        self.assertEqual(fraction([[0.1] * 3] * 29), 0.0)
        self.assertEqual(fraction([]), 0.0)

    def test_nonpositive_mean(self):
        self.assertEqual(fraction([[-0.01] * 3] * 30), 0.0)
        self.assertEqual(fraction([[0.1, -0.1, 0.0]] * 40), 0.0)

    def test_cap(self):
        self.assertEqual(fraction([[0.1] * 3] * 100), 0.01)

    def test_uncapped_value(self):
        rows = [[0.3] * 3, [-0.2] * 3] * 20
        n = len(rows)
        # Ableitung 0.3/(1+.3f) = 0.2/(1-.2f) -> f = 0.1/0.12
        f = (0.3 - 0.2) / (2 * 0.3 * 0.2)
        self.assertAlmostEqual(f, 0.8333333333, places=6)
        self.assertEqual(fraction(rows), min(0.01, f / 4 * n / (n + 30)))

    def test_full_fraction_and_wipeout_row(self):
        self.assertEqual(fraction([[0.2] * 3] * 30), 0.01)
        rows = [[0.5] * 3] * 59 + [[-1.0] * 3]
        v = fraction(rows)
        self.assertTrue(0 < v <= 0.01)

    def test_invalid(self):
        for bad in ([[0.1, 0.1]], [[0.1, 0.1, -1.5]], [[0.1, math.nan, 0.1]],
                    [[0.1, math.inf, 0.1]], [[0.1, "x", 0.1]]):
            with self.assertRaises(ValueError):
                fraction(bad)


if __name__ == "__main__":
    unittest.main()
