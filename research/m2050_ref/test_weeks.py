import unittest

from weeks import without5


class Without5Tests(unittest.TestCase):
    def test_empty_and_nonpositive_weeks(self):
        self.assertEqual(without5([]), 0)
        self.assertEqual(without5([
            ("2026-01-05", -7),
            ("2026-01-12", 0),
            ("2026-01-19", -3),
        ]), -10)

    def test_excludes_five_best_weekly_totals_not_individual_rows(self):
        rows = [
            ("2026-01-05", 100), ("2026-01-06", -99),
            ("2026-01-12", 2),
            ("2026-01-19", 3),
            ("2026-01-26", 4),
            ("2026-02-02", 5),
            ("2026-02-09", 6),
            ("2026-02-16", -7),
        ]
        self.assertEqual(without5(rows), -6)

    def test_iso_year_and_week_cross_calendar_year(self):
        rows = [
            ("2020-12-28", 10), ("2021-01-01", -9),
            ("2021-01-04", 2),
            ("2022-01-03", 3),
            ("2023-01-02", 4),
            ("2024-01-01", 5),
            ("2025-01-06", 6),
        ]
        self.assertEqual(without5(rows), 1)

    def test_fewer_than_five_positive_weeks_and_cutoff_inclusive(self):
        self.assertEqual(without5([
            ("2026-11-23", 2),
            ("2026-11-30", -4),
        ]), -4)

    def test_stable_summation(self):
        self.assertEqual(without5([
            ("2026-01-05", -1e16),
            ("2026-01-06", -1),
            ("2026-01-07", 1e16),
        ]), -1)

    def test_ties_duplicate_dates_and_unsorted_input(self):
        rows = [
            ("2026-01-05", 1), ("2026-01-05", 1),
            ("2026-01-12", 2), ("2026-01-19", 2),
            ("2026-01-26", 2), ("2026-02-02", 2),
            ("2026-02-09", 2), ("2026-02-16", -1),
        ]
        self.assertEqual(without5(rows), 1)
        self.assertEqual(without5(list(reversed(rows))), 1)

    def test_invalid_inputs_are_rejected(self):
        for day in ("2026-12-01", "20261130", "2026-02-30"):
            with self.subTest(day=day), self.assertRaises(ValueError):
                without5([(day, 1)])
        for pnl in (float("nan"), float("inf"), float("-inf")):
            with self.subTest(pnl=pnl), self.assertRaises(ValueError):
                without5([("2026-11-30", pnl)])


if __name__ == "__main__":
    unittest.main()
