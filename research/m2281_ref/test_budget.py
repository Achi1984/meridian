import math
import unittest
from decimal import Decimal
from fractions import Fraction

from research.m2281_ref.budget import weights


class WeightsTest(unittest.TestCase):
    def test_equalizes_sample_volatilities_in_input_order(self):
        paths = [[-0.02, 0.0, 0.02], [-0.01, 0.0, 0.01], [0.03, 0.0, -0.03]]
        result = weights(paths)
        for actual, expected in zip(result, [0.5, 1.0, 1 / 3]):
            self.assertAlmostEqual(actual, expected)
        self.assertEqual(paths[0], [-0.02, 0.0, 0.02])

    def test_single_path_and_equal_volatility(self):
        self.assertEqual(weights([[1, 2]]), [1.0])
        self.assertEqual(weights([[1, 2], [10, 11]]), [1.0, 1.0])

    def test_supports_finite_numeric_types_and_extreme_scales(self):
        self.assertEqual(weights([[Decimal("0"), Decimal("0.1")],
                                  [Fraction(0), Fraction(1, 5)]]), [1.0, 0.5])
        self.assertEqual(weights([[0, 10**400], [0, 2 * 10**400]]), [1.0, 0.5])
        self.assertEqual(weights([[0.0, 5e-324], [0.0, 1e-323]]), [1.0, 0.5])
        self.assertAlmostEqual(weights([[0.0, 1e-200], [0.0, 1.0]])[1] / 1e-200, 1.0)
        self.assertEqual(weights([[-1e308, 1e308], [-5e307, 5e307]]), [0.5, 1.0])
        self.assertEqual(weights([[0.0, 1e-200], [0.0, 1e200]]), [1.0, 0.0])

    def test_invalid_inputs_raise_value_error(self):
        invalid = [
            None, (), [], [None], [[]], [[1]], [[1, 2], [1, 2, 3]],
            [(1, 2)], [[1, 1]], [[0, 1], [2, 2]],
            [[0, True]], [[0, "1"]], [[0, 1j]], [[0, math.nan]],
            [[0, math.inf]], [[0, -math.inf]], [[0, Decimal("NaN")]],
            [[0, Decimal("Infinity")]],
        ]
        for paths in invalid:
            with self.subTest(paths=paths):
                with self.assertRaises(ValueError):
                    weights(paths)


if __name__ == "__main__":
    unittest.main()
