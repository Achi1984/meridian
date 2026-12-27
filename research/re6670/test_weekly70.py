import unittest
from datetime import date

from weekly70 import adjusted


class Weekly70Tests(unittest.TestCase):
    def test_removes_only_five_largest_positive_dollar_weeks(self):
        dates = [date(2026, 1, day) for day in (5, 12, 19, 26)]
        dates += [date(2026, 2, day) for day in (2, 9, 16, 23)]
        equity = [1010, 1030, 1060, 1100, 1150, 1210, 1195, 1195]
        self.assertEqual(adjusted(dates, equity), -5)

    def test_groups_daily_changes_before_ranking_and_keeps_final_costs(self):
        dates = [date(2026, 1, day) for day in (5, 6, 9, 12, 16, 19)]
        equity = [1100, 1020, 1030, 1040, 1035, 1032]
        self.assertEqual(adjusted(dates, equity), -3)

    def test_iso_week_crosses_calendar_year_and_iso_years_are_distinct(self):
        dates = [date(2020, 12, 28), date(2021, 1, 1), date(2021, 1, 4)]
        self.assertEqual(adjusted(dates, [1100, 1010, 1040]), 0)
        dates = [date(2024, 1, 1), date(2025, 1, 1)]
        self.assertEqual(adjusted(dates, [1100, 1050]), -50)

    def test_empty_single_and_nonpositive_weeks(self):
        self.assertEqual(adjusted([], []), 0)
        self.assertEqual(adjusted([date(2026, 1, 5)], [990]), -10)
        self.assertEqual(adjusted([date(2026, 1, 5)], [1010]), 0)
        self.assertEqual(
            adjusted([date(2026, 1, 5), date(2026, 1, 12)], [1000, 980]),
            -20,
        )

    def test_rejects_mismatched_lengths_and_non_increasing_dates(self):
        day = date(2026, 1, 5)
        with self.assertRaises(ValueError):
            adjusted([day], [])
        for dates in ([day, day], [date(2026, 1, 6), day]):
            with self.subTest(dates=dates), self.assertRaises(ValueError):
                adjusted(dates, [1000, 1000])


if __name__ == "__main__":
    unittest.main()

