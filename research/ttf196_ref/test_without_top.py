import unittest

from without_top import without_top


class WithoutTopTests(unittest.TestCase):
    def test_removes_largest_positive_weeks_only(self):
        returns = [0.1, -0.2, 0.3, 0, 0.2]
        self.assertAlmostEqual(without_top(returns, 0), 1.1 * 0.8 * 1.3 * 1.2 - 1)
        self.assertAlmostEqual(without_top(returns, 2), 1.1 * 0.8 - 1)
        self.assertAlmostEqual(without_top(returns, 10), 0.8 - 1)
        self.assertEqual(returns, [0.1, -0.2, 0.3, 0, 0.2])

    def test_tied_winners_remove_exactly_n(self):
        self.assertAlmostEqual(without_top([0.3, 0.3, -0.1], 1), 1.3 * 0.9 - 1)
        self.assertAlmostEqual(without_top([0.3, 0.3, -0.1], 2), -0.1)

    def test_no_winners_empty_and_total_loss(self):
        self.assertAlmostEqual(without_top([0, -0.1, -0.2], 3), 0.9 * 0.8 - 1)
        self.assertEqual(without_top([], 4), 0)
        self.assertEqual(without_top(iter([0.2, -1, 0.4]), 1), -1)

    def test_invalid_n(self):
        for n in (-1, 1.5, True, None, "1"):
            with self.subTest(n=n), self.assertRaises(ValueError):
                without_top([0.1], n)

    def test_invalid_returns_even_when_winners_are_removed(self):
        for value in (float("nan"), float("inf"), -float("inf"), -1.01, True, None, "0.1", 10**400):
            with self.subTest(value=value), self.assertRaises(ValueError):
                without_top([0.5, value], 2)

    def test_nonfinite_compounding_is_rejected(self):
        with self.assertRaises(ValueError):
            without_top([1e308, 1e308], 0)

    def test_intermediate_overflow_does_not_change_finite_result(self):
        self.assertEqual(without_top([1e308, 1e308, -1], 0), -1)
        self.assertAlmostEqual(
            without_top([1e200, 1e200] + [-0.9] * 200, 0) / 1e200,
            1.0,
        )


if __name__ == "__main__":
    unittest.main()
