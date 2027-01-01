import math
import unittest

from drawdown import max_drawdown


class MaxDrawdownTests(unittest.TestCase):
    def test_initial_equity_is_a_peak(self):
        self.assertEqual(max_drawdown([100, 80, 90]), (-0.2, 0, 1))

    def test_later_peak_and_deepest_relative_loss(self):
        self.assertEqual(max_drawdown([100, 80, 200, 150, 160]), (-0.25, 2, 3))

    def test_single_flat_and_increasing_curves(self):
        for curve in ([100], [100, 100, 100], [100, 110, 120]):
            with self.subTest(curve=curve):
                self.assertEqual(max_drawdown(curve), (0.0, 0, 0))

    def test_ties_keep_first_peak_and_trough(self):
        self.assertEqual(max_drawdown([100, 100, 80, 80]), (-0.2, 0, 2))
        self.assertEqual(max_drawdown([100, 80, 200, 160]), (-0.2, 0, 1))
        self.assertEqual(max_drawdown([100, 80, 100, 70]), (-0.3, 0, 3))

    def test_iterable_and_extreme_values(self):
        self.assertEqual(max_drawdown(iter([100, 50])), (-0.5, 0, 1))
        self.assertEqual(max_drawdown([1e308, 5e307]), (-0.5, 0, 1))
        self.assertEqual(max_drawdown([1e308, 1e-300, 1e308, 5e-301]), (-1.0, 0, 3))

    def test_empty_curve_is_invalid(self):
        with self.assertRaises(ValueError):
            max_drawdown([])

    def test_invalid_values_even_after_a_drawdown(self):
        for value in (0, -1, math.nan, math.inf, -math.inf, 10**400):
            with self.subTest(value=value), self.assertRaises(ValueError):
                max_drawdown([100, 80, value])

    def test_non_numeric_values_are_invalid(self):
        for value in (None, "100", True, 1j):
            with self.subTest(value=value), self.assertRaises(TypeError):
                max_drawdown([100, value])


if __name__ == "__main__":
    unittest.main()
