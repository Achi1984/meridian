import unittest

from tails_ref import tails


class TailsReferenceTest(unittest.TestCase):
    def test_single_day(self):
        self.assertEqual(tails([-0.2], [0.1]), (1, 1, 0.1, -0.2))

    def test_tail_size_boundaries_and_full_overlap(self):
        for n, k in ((1, 1), (19, 1), (20, 1), (21, 2), (40, 2), (41, 3)):
            with self.subTest(n=n):
                values = list(range(n))
                self.assertEqual(tails(values, values), (k, k, (k - 1) / 2, (k - 1) / 2))
                self.assertEqual(values, list(range(n)))

    def test_cross_means_use_opposite_series(self):
        a = [-3, -2] + [0] * 19
        b = [10, 20, -8, -7] + [1] * 17
        self.assertEqual(tails(a, b), (2, 0, 15, 0))
        self.assertEqual(tails(b, a), (2, 0, 0, 15))

    def test_ties_choose_earlier_indices_in_both_lists(self):
        a = [-5, -5, -5] + [0] * 18
        b = [-1, -1, -10] + [0] * 18
        self.assertEqual(tails(a, b), (2, 1, -1, -5))

    def test_mean_does_not_overflow_for_finite_values(self):
        self.assertEqual(tails([1e308] * 21, [1e308] * 21), (2, 2, 1e308, 1e308))

    def test_invalid_lengths_and_nonfinite_values(self):
        for a, b in (([], []), ([1], []), ([], [1]), ([1, 2], [1])):
            with self.subTest(a=a, b=b), self.assertRaises(ValueError):
                tails(a, b)
        for value in (float("nan"), float("inf"), float("-inf")):
            for a, b in (([value], [0]), ([0], [value])):
                with self.subTest(a=a, b=b), self.assertRaises(ValueError):
                    tails(a, b)


if __name__ == "__main__":
    unittest.main()
