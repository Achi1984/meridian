import unittest

from path_ref import metrics


class TestMetrics(unittest.TestCase):
    def assert_metrics(self, returns, wealth, drawdown):
        actual_wealth, actual_drawdown = metrics(returns)
        self.assertAlmostEqual(actual_wealth, wealth)
        self.assertAlmostEqual(actual_drawdown, drawdown)

    def test_empty_and_flat_paths(self):
        self.assert_metrics([], 1.0, 0.0)
        self.assert_metrics([0.0, 0.0], 1.0, 0.0)

    def test_initial_loss_counts_from_starting_wealth(self):
        self.assert_metrics([-0.2], 0.8, 0.2)

    def test_compounding_and_no_drawdown(self):
        self.assert_metrics([0.1, 0.2], 1.32, 0.0)

    def test_drawdown_from_intermediate_peak_survives_recovery(self):
        self.assert_metrics([0.5, -0.2, 0.5], 1.8, 0.2)

    def test_largest_drawdown_across_multiple_peaks(self):
        self.assert_metrics([-0.1, 1.0, -0.25, 0.1, -0.2], 1.188, 0.34)


if __name__ == "__main__":
    unittest.main()
