import unittest
from fractions import Fraction

from copilot141 import stats


class DownsideTests(unittest.TestCase):
    def test_paired_loss_weeks_and_worst_five(self):
        a = [-1, -3, 0, -2, -3, 2, -4, -3]
        b = [10, -1, -100, 4, -2, -100, 8, 16]
        self.assertEqual(stats(a, b), (6, 2, 35, 25))

    def test_ties_at_cutoff_prefer_earlier_indices(self):
        self.assertEqual(stats([-1] * 6, [1, 2, 4, 8, 16, 32]), (6, 0, 63, 31))

    def test_fewer_than_five_and_zero_are_not_losses(self):
        self.assertEqual(stats([0, -1, 3, -2], [-9, -4, -9, 7]), (2, 1, 3, 3))
        self.assertEqual(stats([0, 1], [-2, -3]), (0, 0, 0, 0))

    def test_finite_rational_values(self):
        large = 10**400
        self.assertEqual(stats([-large, Fraction(-1, 2)], [large, Fraction(1, 2)]),
                         (2, 0, large + Fraction(1, 2), large + Fraction(1, 2)))

    def test_invalid_inputs_raise_value_error(self):
        invalid = [
            ([], []), ([1], []), ([], [1]), ((1,), [1]), ([1], (1,)),
            (None, [1]), ([1], None), ([float("nan")], [1]),
            ([1], [float("inf")]), ([-float("inf")], [1]),
            ([True], [1]), ([1], [False]), (["1"], [1]), ([1], [None]),
        ]
        for a, b in invalid:
            with self.subTest(a=a, b=b), self.assertRaises(ValueError):
                stats(a, b)


if __name__ == "__main__":
    unittest.main()
