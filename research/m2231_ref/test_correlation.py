import math
import unittest
from fractions import Fraction

from research.m2231_ref.correlation import corr


class CorrelationTests(unittest.TestCase):
    def test_known_correlations(self):
        cases = [
            ([1, 2, 3], [2, 4, 6], 1.0),
            ([1, 2, 3], [6, 4, 2], -1.0),
            ([-1, 0, 1], [1, -2, 1], 0.0),
            ([1, 2, 3], [1, 3, 2], 0.5),
            ([3, 1], [-7, 4], -1.0),
        ]
        for a, b, expected in cases:
            with self.subTest(a=a, b=b):
                result = corr(a, b)
                self.assertIsInstance(result, float)
                self.assertAlmostEqual(result, expected)
                self.assertAlmostEqual(corr(b, a), expected)

    def test_short_and_constant_series(self):
        for a, b in [([], []), ([1], [2]), ([1, 1], [1, 2]),
                     ([1, 2], [3, 3]), ([0, 0], [0, 0])]:
            with self.subTest(a=a, b=b):
                self.assertIsNone(corr(a, b))

    def test_invalid_inputs_even_when_short(self):
        cases = [
            ([], [1]), (None, []), ((1, 2), [1, 2]),
            ([float("nan")], [1]), ([1], [float("inf")]),
            ([1, -float("inf")], [1, 2]), ([True], [1]),
            (["1"], [1]), ([None], [1]), ([1 + 2j], [1]),
        ]
        for a, b in cases:
            with self.subTest(a=a, b=b):
                with self.assertRaises(ValueError):
                    corr(a, b)

    def test_extreme_and_near_constant_values(self):
        tiny = math.ulp(0.0)
        large = 1e308
        adjacent = math.nextafter(large, math.inf)
        for a in [[-large, 0.0, large], [0.0, tiny, 2 * tiny],
                  [large, adjacent, large], [2**1000, 2**1000 + 1, 2**1000 + 2],
                  [Fraction(1, 10**400), Fraction(2, 10**400), Fraction(3, 10**400)]]:
            with self.subTest(a=a):
                self.assertAlmostEqual(corr(a, a), 1.0)
                self.assertAlmostEqual(corr(a, [-x for x in a]), -1.0)


if __name__ == "__main__":
    unittest.main()
