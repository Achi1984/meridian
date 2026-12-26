import math
import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from weights import weights  # noqa: E402

A = [1, -2, 3, -1, 2, -3, 1, 0, 2, -1, 1, -2, 3]
B_NEG = [-x for x in A]  # Korrelation -1, gleiche Streuung


class WeightsTest(unittest.TestCase):
    def test_short_history(self):
        self.assertEqual(weights(A[:12], B_NEG[:12]), (0.5, 0.5))
        self.assertEqual(weights([], []), (0.5, 0.5))

    def test_constant_series(self):
        self.assertEqual(weights([0] * 13, B_NEG), (0.5, 0.5))
        self.assertEqual(weights(A, [2.5] * 13), (0.5, 0.5))

    def test_equal_vol_negative_corr(self):
        a, b = weights(A, B_NEG)
        self.assertAlmostEqual(a, 0.5)
        self.assertAlmostEqual(b, 0.5)

    def test_inverse_vol_share(self):
        b = [2 * x for x in B_NEG]  # sdB = 2 sdA -> A = 2/3
        wa, wb = weights(A, b)
        self.assertAlmostEqual(wa, 2 / 3)
        self.assertAlmostEqual(wb, 1 / 3)

    def test_clipping(self):
        b = [10 * x for x in B_NEG]  # 10/11 -> 0.75
        self.assertEqual(weights(A, b), (0.75, 0.25))
        wa, wb = weights(b, A)
        self.assertAlmostEqual(wa, 0.25)
        self.assertAlmostEqual(wb, 0.75)

    def test_high_correlation_halves(self):
        wa, wb = weights(A, list(A))
        self.assertAlmostEqual(wa, 0.25)
        self.assertAlmostEqual(wb, 0.25)

    def test_only_last_13(self):
        old = [1000, -1000, 500]
        self.assertEqual(weights(old + A, old[::-1] + B_NEG), weights(A, B_NEG))

    def test_returns_tuple(self):
        self.assertIsInstance(weights(A, B_NEG), tuple)
        self.assertIsInstance(weights([1], [2]), tuple)

    def test_rejects_bad_values(self):
        for bad in (math.inf, -math.inf, math.nan, True, "1", None):
            with self.assertRaises((TypeError, ValueError)):
                weights(A[:12] + [bad], B_NEG)
            with self.assertRaises((TypeError, ValueError)):
                weights(A, B_NEG[:12] + [bad])
        with self.assertRaises((TypeError, ValueError)):
            weights([math.nan] + A, [0] + B_NEG)  # auch außerhalb des Fensters

    def test_rejects_unequal_length(self):
        with self.assertRaises(ValueError):
            weights(A, B_NEG[:-1])


if __name__ == "__main__":
    unittest.main()
