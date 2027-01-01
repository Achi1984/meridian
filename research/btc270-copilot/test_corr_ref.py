import math
import unittest
from fractions import Fraction

from corr_ref import corr


class CorrelationTests(unittest.TestCase):
    def test_return_correlation_not_price_correlation(self):
        a = [1, 2, 1, 1] * 24 + [1]
        b = [1, 2, 2, 1] * 24 + [1]
        self.assertAlmostEqual(corr(a, b), 15 / 19)
        self.assertAlmostEqual(corr(b, a), 15 / 19)

    def test_identical_and_opposite_returns(self):
        a = [1, 2] * 48 + [1]
        b = [2, 1] * 48 + [2]
        self.assertAlmostEqual(corr(a, a), 1)
        self.assertAlmostEqual(corr(a, b), -1)

    def test_extreme_finite_prices_and_tiny_changes(self):
        extremes = [1e-300, 1e300] * 48 + [1e-300]
        tiny = [Fraction(1), Fraction(10**400 + 1, 10**400)] * 48 + [Fraction(1)]
        self.assertAlmostEqual(corr(extremes, extremes), 1)
        self.assertAlmostEqual(corr(tiny, tiny), 1)

    def test_requires_exactly_97_prices_on_both_sides(self):
        valid = [1, 2] * 48 + [1]
        for invalid in (valid[:-1], valid + [1], None):
            with self.subTest(invalid=invalid):
                with self.assertRaises(ValueError):
                    corr(invalid, valid)
                with self.assertRaises(ValueError):
                    corr(valid, invalid)

    def test_rejects_nonpositive_nonfinite_and_nonnumeric_prices(self):
        valid = [1, 2] * 48 + [1]
        for value in (0, -1, math.inf, -math.inf, math.nan, "1", True, None):
            invalid = valid.copy()
            invalid[42] = value
            with self.subTest(value=value):
                with self.assertRaises(ValueError):
                    corr(invalid, valid)
                with self.assertRaises(ValueError):
                    corr(valid, invalid)

    def test_rejects_zero_return_variance_in_either_series(self):
        varying = [1, 2] * 48 + [1]
        for constant_returns in ([1] * 97, [2**i for i in range(97)]):
            with self.subTest(constant_returns=constant_returns):
                with self.assertRaises(ValueError):
                    corr(constant_returns, varying)
                with self.assertRaises(ValueError):
                    corr(varying, constant_returns)


if __name__ == "__main__":
    unittest.main()
