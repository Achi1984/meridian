import importlib.util
import math
from pathlib import Path
import unittest


ROOT = Path(__file__).resolve().parents[1]
SPEC = importlib.util.spec_from_file_location(
    "qt100_copilot_pair_ref",
    ROOT / "research/qt100-copilot/pair_ref.py",
)
PAIR_REF = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(PAIR_REF)
metrics = PAIR_REF.metrics


class MetricsTest(unittest.TestCase):
    def test_counts_only_weeks_where_both_returns_are_negative(self):
        count, _, _ = metrics([-0.1, 0.0, -0.2, -0.1], [-0.2, -0.1, 0.0, -0.3])

        self.assertEqual(count, 2)

    def test_compounds_two_separate_500_dollar_balances(self):
        count, ending_wealth, _ = metrics([1.0, -0.5], [-0.5, 1.0])

        self.assertEqual(count, 0)
        self.assertEqual(ending_wealth, 1000.0)

    def test_drawdown_uses_combined_wealth_and_includes_initial_peak(self):
        _, ending_wealth, max_drawdown = metrics(
            [0.2, -0.5, -0.1],
            [0.0, -0.2, 0.1],
        )

        self.assertAlmostEqual(ending_wealth, 710.0)
        self.assertAlmostEqual(max_drawdown, 4 / 11)

    def test_rejects_empty_or_differently_sized_series(self):
        for a, b in (([], []), ([0.1], []), ([], [0.1]), ([0.1], [0.1, 0.2])):
            with self.subTest(a=a, b=b):
                with self.assertRaises(ValueError):
                    metrics(a, b)

    def test_rejects_returns_that_are_not_finite_or_greater_than_minus_one(self):
        for invalid in (-1, float("nan"), float("inf"), float("-inf")):
            with self.subTest(invalid=invalid):
                with self.assertRaises(ValueError):
                    metrics([invalid], [0.0])

    def test_rejects_wealth_that_overflows_float_range(self):
        with self.assertRaisesRegex(ValueError, "finite float range"):
            metrics([1e308], [0.0])

    def test_returns_zero_drawdown_for_nondeclining_combined_wealth(self):
        _, _, max_drawdown = metrics([0.1, 0.0], [0.0, 0.1])

        self.assertEqual(max_drawdown, 0.0)
        self.assertTrue(math.isfinite(max_drawdown))


if __name__ == "__main__":
    unittest.main()
