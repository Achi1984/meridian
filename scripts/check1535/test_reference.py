import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from reference import cohort  # noqa: E402


class CohortTest(unittest.TestCase):
    def test_okx_first(self):
        self.assertEqual(cohort("2024-05-02", "2024-05-01"), "okx_first")

    def test_binance_first(self):
        self.assertEqual(cohort("2024-05-01", "2024-05-02"), "binance_first")

    def test_same(self):
        self.assertEqual(cohort("2024-05-01", "2024-05-01"), "same")

    def test_month_and_year_boundary(self):
        self.assertEqual(cohort("2025-01-01", "2024-12-31"), "okx_first")

    def test_invalid(self):
        for b, o in [("x", "2024-01-01"), ("2024-01-01", "2024-13-01"), ("", "2024-01-01"), (None, "2024-01-01"), ("2024-01-01", 5)]:
            with self.assertRaises(ValueError):
                cohort(b, o)


if __name__ == "__main__":
    unittest.main()
