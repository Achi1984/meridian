import math
import unittest

from concentration_ref import audit


class TestConcentrationReference(unittest.TestCase):
    def test_mixed_results_and_recovery(self):
        self.assertEqual(audit([4, -6, 3, -4, 9, -2]), (4, -12, 7))

    def test_initial_losses_count_from_zero(self):
        self.assertEqual(audit([-3, -2, 10, -1]), (4, -3, 5))

    def test_all_losses_and_duplicate_highest_values(self):
        self.assertEqual(audit([-1, -1, -2, -4]), (-8, -4, 8))
        self.assertEqual(audit([5, 5, 5, 5, -2]), (18, 3, 2))

    def test_fewer_than_three_results_and_generator(self):
        self.assertEqual(audit(iter([2, -3])), (-1, 0, 3))
        self.assertEqual(audit([0]), (0, 0, 0))
        self.assertEqual(audit([-3, -2, -1]), (-6, 0, 6))

    def test_drawdown_depends_on_order_without_mutating_input(self):
        values = [3, -1, -4, 2]
        self.assertEqual(audit(values), (0, -4, 5))
        self.assertEqual(values, [3, -1, -4, 2])
        self.assertEqual(audit([-4, -1, 2, 3]), (0, -4, 5))
        self.assertEqual(audit([-4, 3, 2, -1]), (0, -4, 4))

    def test_sum_is_not_derived_by_subtracting_top_values(self):
        self.assertEqual(audit([1e16, 1, -1e16, -2]), (-1, -1e16, 1e16 + 2))

    def test_small_drawdown_after_large_gain(self):
        self.assertEqual(audit([1e16, -1, -1])[2], 2)

    def test_empty_or_nonfinite_input_is_rejected(self):
        for values in ([], [math.nan], [1, math.inf], [-math.inf, 2]):
            with self.subTest(values=values), self.assertRaises(ValueError):
                audit(values)


if __name__ == "__main__":
    unittest.main()
