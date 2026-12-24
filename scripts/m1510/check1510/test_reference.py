import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from reference import calendar  # noqa: E402


class CalendarTest(unittest.TestCase):
    def test_prior(self):
        self.assertEqual(calendar("2024-01-01", "2023-12-01"), ("2023-12-31", 61, "prior"))

    def test_same_day(self):
        self.assertEqual(calendar("2024-01-31", "2024-03-01"), ("2024-03-01", 0, "same_day"))

    def test_later_negative(self):
        self.assertEqual(calendar("2024-01-01", "2024-03-01"), ("2024-01-31", -30, "later"))

    def test_earliest_is_okx(self):
        self.assertEqual(calendar("2024-02-10", "2024-02-01")[0], "2024-03-02")

    def test_leap_year(self):
        self.assertEqual(calendar("2024-02-01", "2024-02-01"), ("2024-03-02", 30, "prior"))


if __name__ == "__main__":
    unittest.main()
