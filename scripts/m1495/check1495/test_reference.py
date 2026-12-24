import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from reference import threshold  # noqa: E402


class ThresholdTest(unittest.TestCase):
    def test_no_costs_no_credit(self):
        self.assertAlmostEqual(threshold(100, 0, 0), 110.0)

    def test_costs_lower_threshold(self):
        # c = 0.01: (1.10 - 0.01) / 1.01
        self.assertAlmostEqual(threshold(100, 0, 100), 100 * 1.09 / 1.01)

    def test_budget_exactly_used(self):
        entry, credit, bps = 50.0, -0.02, 25
        p = threshold(entry, credit, bps)
        c = bps / 1e4
        loss = (p - entry) / entry + c + c * p / entry - credit
        self.assertAlmostEqual(loss, 0.10)

    def test_credit_capped_at_110_percent(self):
        self.assertAlmostEqual(threshold(100, 0.5, 10), 110.0)

    def test_payment_lowers_threshold(self):
        self.assertLess(threshold(100, -0.05, 10), threshold(100, 0, 10))

    def test_exhausted_budget_floors_at_zero(self):
        self.assertEqual(threshold(100, -5.0, 10), 0.0)

    def test_invalid_input(self):
        with self.assertRaises(ValueError):
            threshold(0, 0, 10)
        with self.assertRaises(ValueError):
            threshold(100, 0, -1)


if __name__ == "__main__":
    unittest.main()
