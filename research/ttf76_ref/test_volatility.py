import itertools
import math
import sys
import unittest

from volatility import scale


class VolatilityScaleTests(unittest.TestCase):
    def test_constant_returns_have_unit_scale(self):
        for value in (0.0, 0.01, -0.5):
            with self.subTest(value=value):
                self.assertEqual(scale([value] * 28), 1.0)

    def test_low_volatility_is_not_scaled_up(self):
        self.assertEqual(scale([0.001, -0.001] * 14), 1.0)

    def test_sample_volatility_and_annualization(self):
        returns = [0.02, -0.02] * 14
        sample_deviation = 0.02 * math.sqrt(28 / 27)
        expected = 0.20 / (sample_deviation * math.sqrt(365))
        self.assertAlmostEqual(scale(returns), expected)

    def test_threshold(self):
        daily = 0.20 / math.sqrt(365) / math.sqrt(28 / 27)
        self.assertAlmostEqual(scale([daily, -daily] * 14), 1.0)
        self.assertLess(scale([daily * 1.01, -daily * 1.01] * 14), 1.0)

    def test_extreme_finite_values_do_not_overflow(self):
        result = scale([sys.float_info.max, -sys.float_info.max] * 14)
        self.assertGreater(result, 0.0)
        expected = 0.20 / math.sqrt(365) / math.sqrt(28 / 27)
        self.assertAlmostEqual(result * sys.float_info.max, expected)

    def test_accepts_one_pass_iterables(self):
        self.assertEqual(scale(iter([0.0] * 28)), 1.0)

    def test_rejects_wrong_length(self):
        for returns in ([], [0.0] * 27, [0.0] * 29, itertools.count()):
            with self.subTest(returns=returns):
                with self.assertRaises(ValueError):
                    scale(returns)

    def test_rejects_invalid_values(self):
        invalid = (None, True, "0.1", complex(0, 1), math.nan, math.inf, -math.inf, 10**400)
        for value in invalid:
            with self.subTest(value=value):
                with self.assertRaises(ValueError):
                    scale([0.0] * 27 + [value])
        with self.assertRaises(ValueError):
            scale(None)


if __name__ == "__main__":
    unittest.main()
