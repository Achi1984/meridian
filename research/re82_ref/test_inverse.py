import math
import unittest

from inverse import weights


class InverseVolatilityTests(unittest.TestCase):
    def test_scaled_series_produce_inverse_weights(self):
        base = [-0.01, 0.01] * 126
        result = weights([base, [2 * value for value in base],
                          [4 * value for value in base]])
        for actual, expected in zip(result, [4 / 7, 2 / 7, 1 / 7]):
            self.assertAlmostEqual(actual, expected)
        self.assertAlmostEqual(sum(result), 1.0)

    def test_equal_volatility_with_different_means(self):
        base = [-0.01, 0.01] * 126
        result = weights([base, [value + 0.1 for value in base],
                          [value - 0.2 for value in base]])
        for weight in result:
            self.assertAlmostEqual(weight, 1 / 3)

    def test_small_volatilities_do_not_overflow_inverse(self):
        base = [-1e-310, 1e-310] * 126
        result = weights([base, [2 * value for value in base],
                          [4 * value for value in base]])
        for actual, expected in zip(result, [4 / 7, 2 / 7, 1 / 7]):
            self.assertAlmostEqual(actual, expected)

    def test_invalid_shapes_are_rejected(self):
        valid = [-0.01, 0.01] * 126
        for series in ([], [valid] * 2, [valid] * 4,
                       [valid, valid, valid[:-1]], [valid, valid, valid + [0]]):
            with self.subTest(length=len(series)):
                with self.assertRaises(ValueError):
                    weights(series)

    def test_zero_or_nonfinite_volatility_is_rejected(self):
        valid = [-0.01, 0.01] * 126
        for bad in ([0.01] * 252, [math.nan] + valid[1:],
                    [math.inf] + valid[1:], ["bad"] + valid[1:]):
            with self.subTest(value=bad[0]):
                with self.assertRaises(ValueError):
                    weights([valid, bad, valid])


if __name__ == "__main__":
    unittest.main()
