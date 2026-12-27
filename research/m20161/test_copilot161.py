import math
import unittest
from decimal import Decimal
from fractions import Fraction

from copilot161 import effects


class EffectsTests(unittest.TestCase):
    def test_symmetric_decomposition(self):
        cases = [
            (10, 2, 20, 3, (25, 15)),
            (10, -2, 20, 3, (5, 75)),
            (20, 3, 10, 2, (-25, -15)),
            (10, 2, 10, 2, (0, 0)),
            (10, 2, 20, 2, (20, 0)),
            (10, 2, 10, 3, (0, 10)),
            (2, 3, 3, 2, (Fraction(5, 2), Fraction(-5, 2))),
            (3, Decimal("1.5"), 5, Fraction(5, 2), (4, 4)),
        ]
        for n0, m0, n1, m1, expected in cases:
            with self.subTest(n0=n0, m0=m0, n1=n1, m1=m1):
                result = effects(n0, m0, n1, m1)
                self.assertEqual(result, expected)
                self.assertAlmostEqual(sum(result), n1 * float(m1) - n0 * float(m0))

    def test_reversing_periods_negates_both_effects(self):
        forward = effects(7, -1.25, 13, 2.75)
        backward = effects(13, 2.75, 7, -1.25)
        self.assertEqual(backward, tuple(-value for value in forward))

    def test_exact_arithmetic_for_finite_means_and_large_counts(self):
        cases = [
            (3, 0.1, 7, 0.3),
            (10**400, Decimal("1e1000"), 10**400 + 1, Fraction(1, 3)),
            (1, Decimal("1e-1000"), 2, 0),
        ]
        for n0, m0, n1, m1 in cases:
            with self.subTest(n0=n0, m0=m0, n1=n1, m1=m1):
                result = effects(n0, m0, n1, m1)
                self.assertEqual(sum(result), n1 * Fraction(m1) - n0 * Fraction(m0))

    def test_invalid_counts(self):
        for value in (0, -1, 1.0, True, False, "1", None, math.inf):
            for args in ((value, 1, 2, 3), (2, 1, value, 3)):
                with self.subTest(args=args), self.assertRaises(ValueError):
                    effects(*args)

    def test_invalid_means(self):
        for value in (math.nan, math.inf, -math.inf, True, "1", None, 1j, Decimal("NaN")):
            for args in ((1, value, 2, 3), (1, 2, 2, value)):
                with self.subTest(args=args), self.assertRaises(ValueError):
                    effects(*args)


if __name__ == "__main__":
    unittest.main()
