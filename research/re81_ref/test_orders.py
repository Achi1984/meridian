import unittest

from research.re81_ref.orders import solve


class SolveTests(unittest.TestCase):
    def test_no_trades_and_empty_portfolio(self):
        self.assertEqual(solve([50, 50], 0, [0.5, 0.5], 0.01, 2), 100.0)
        self.assertEqual(solve([], 100, [], 0.01, 2), 100.0)
        self.assertEqual(solve([], 0, [], 0, 0), 0.0)

    def test_costs_use_post_fee_targets(self):
        self.assertAlmostEqual(solve([50, 50], 10, [0.5, 0.5], 0.01, 1), 109 / 1.01)
        self.assertAlmostEqual(solve([50, 50], 0, [1, 0], 0.01, 1), 98 / 1.01)

    def test_cash_reserve_and_sales(self):
        self.assertAlmostEqual(solve([100, 0], 0, [0.25, 0.25], 0.02, 1), 96.0)
        self.assertAlmostEqual(solve([100], 0, [0], 0.01, 1), 98.0)

    def test_fixed_cost_uses_pre_fee_targets_and_strict_threshold(self):
        self.assertEqual(solve([0], 1e-8, [1], 0, 1), 1e-8)
        self.assertEqual(solve([0], 2e-8, [1], 0, 1e-8), 1e-8)
        self.assertAlmostEqual(solve([50, 0], 50, [0.5, 0.5], 0.1, 1), 94.0)
        self.assertEqual(solve([49], 51, [0.5], 0, 2), 98.0)

    def test_large_fee_can_have_two_roots(self):
        self.assertAlmostEqual(solve([60], 40, [1], 2, 1), 73.0)
        self.assertEqual(solve([100], 0, [1], 2, 0), 100.0)
        self.assertAlmostEqual(solve([0], 1, [1], 1e100, 0) / 1e-100, 1.0)

    def test_exactly_zero_remaining(self):
        self.assertEqual(solve([0], 1, [1], 0, 1), 0.0)

    def test_invalid_or_unaffordable_inputs(self):
        cases = [
            ([1], 0, [], 0, 0),
            ([1], 0, [1.01], 0, 0),
            ([-1], 0, [1], 0, 0),
            ([1], -1, [1], 0, 0),
            ([1], 0, [-1], 0, 0),
            ([1], 0, [1], -1, 0),
            ([1], 0, [1], 0, float("nan")),
            ([0], 1, [1], 0, 2),
            ([60], 40, [1], 2, 101),
        ]
        for case in cases:
            with self.subTest(case=case), self.assertRaises(ValueError):
                solve(*case)


if __name__ == "__main__":
    unittest.main()
