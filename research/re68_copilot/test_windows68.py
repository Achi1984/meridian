import calendar
from datetime import date, timedelta
import unittest

from windows68 import windows


def monthly_samples(count):
    dates, equity = [], []
    for index in range(count):
        year, month = divmod(2025 * 12 + index, 12)
        month += 1
        first = date(year, month, 1)
        last = date(year, month, calendar.monthrange(year, month)[1])
        while first.weekday() >= 5:
            first += timedelta(days=1)
        while last.weekday() >= 5:
            last -= timedelta(days=1)
        dates.extend((first, last))
        equity.extend((1010 + 100 * index, 1080 + 100 * index))
    return dates, equity


class RollingWindowsTests(unittest.TestCase):
    def test_monthly_steps_and_pre_window_equity_through_november_2026(self):
        dates, equity = monthly_samples(23)
        result = windows(dates, equity)
        self.assertEqual(len(result), 12)
        self.assertEqual(result[0][:2], ("2025-01", "2025-12"))
        self.assertAlmostEqual(result[0][2], 2180 / 1000 - 1)
        self.assertEqual(result[1][:2], ("2025-02", "2026-01"))
        self.assertAlmostEqual(result[1][2], 2280 / 1080 - 1)
        self.assertEqual(result[-1][:2], ("2025-12", "2026-11"))
        self.assertAlmostEqual(result[-1][2], 3280 / 2080 - 1)

    def test_exactly_twelve_months_and_shorter_series(self):
        dates, equity = monthly_samples(12)
        self.assertEqual(len(windows(dates, equity)), 1)
        self.assertEqual(windows(dates[:-2], equity[:-2]), [])
        self.assertEqual(windows([], []), [])

    def test_loss_is_a_negative_decimal_return(self):
        dates, equity = monthly_samples(12)
        equity[-1] = 900
        self.assertAlmostEqual(windows(dates, equity)[0][2], -0.1)

    def test_calendar_months_without_observations(self):
        result = windows([date(2025, 1, 2), date(2026, 2, 27)], [1100, 1200])
        self.assertEqual([row[:2] for row in result], [
            ("2025-01", "2025-12"),
            ("2025-02", "2026-01"),
            ("2025-03", "2026-02"),
        ])
        for row, expected in zip(result, (0.1, 0.0, 1200 / 1100 - 1)):
            self.assertAlmostEqual(row[2], expected)

    def test_mismatched_lengths_rejected(self):
        with self.assertRaises(ValueError):
            windows([date(2025, 1, 2)], [])


if __name__ == "__main__":
    unittest.main()
