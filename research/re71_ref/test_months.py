import unittest

from months import group


class GroupMonthsTests(unittest.TestCase):
    def test_groups_calendar_months_and_calculates_summary(self):
        self.assertEqual(
            group([
                ("2022-01", 4.0),
                ("2023-01", -1.0),
                ("2024-01", 2.0),
                ("2025-01", 3.0),
                ("2024-02", 0.0),
            ]),
            {
                1: (4, 3, 2.5),
                2: (1, 0, 0.0),
            },
        )

    def test_empty_rows_return_empty_summary(self):
        self.assertEqual(group([]), {})

    def test_rejects_duplicate_start_month(self):
        with self.assertRaisesRegex(ValueError, "duplicate start month"):
            group([("2024-01", 1.0), ("2024-01", 2.0)])

    def test_rejects_invalid_start_month(self):
        for start in ("2024-1", "2024-13", "2024-02-01"):
            with self.subTest(start=start), self.assertRaises(ValueError):
                group([(start, 1.0)])

    def test_rejects_non_finite_excess_return(self):
        with self.assertRaisesRegex(ValueError, "must be finite"):
            group([("2024-01", float("nan"))])


if __name__ == "__main__":
    unittest.main()
