import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from reference import rising  # noqa: E402

NOW = "2026-03-10 23:45:00"
H6 = "2026-03-10 17:45:00"
H24 = "2026-03-09 23:45:00"
H72 = "2026-03-07 23:45:00"


class RisingTest(unittest.TestCase):
    def test_windows(self):
        h = {NOW: 100.0, H6: 90.0, H24: 100.0, H72: 110.0}
        self.assertTrue(rising(h, "2026-03-11", 6))
        self.assertFalse(rising(h, "2026-03-11", 24))  # gleich: nicht strikt
        self.assertFalse(rising(h, "2026-03-11", 72))

    def test_exact_hours_not_neighbour(self):
        h = {NOW: 100.0, "2026-03-10 17:30:00": 50.0}
        self.assertIsNone(rising(h, "2026-03-11", 6))

    def test_value_after_day_start_ignored(self):
        h = {NOW: 100.0, H6: 90.0, "2026-03-11 00:00:00": 1.0}
        self.assertTrue(rising(h, "2026-03-11", 6))

    def test_missing(self):
        self.assertIsNone(rising({NOW: 1.0}, "2026-03-11", 6))
        self.assertIsNone(rising({H6: 1.0}, "2026-03-11", 6))
        self.assertIsNone(rising({}, "2026-03-11", 6))

    def test_invalid_values(self):
        for bad in (0.0, -1.0, float("nan"), float("inf"), None, "5", True):
            self.assertIsNone(rising({NOW: bad, H6: 1.0}, "2026-03-11", 6))
            self.assertIsNone(rising({NOW: 2.0, H6: bad}, "2026-03-11", 6))

    def test_invalid_input(self):
        self.assertIsNone(rising({NOW: 2.0, H6: 1.0}, "kein-datum", 6))
        self.assertIsNone(rising({NOW: 2.0, H6: 1.0}, None, 6))
        self.assertIsNone(rising(None, "2026-03-11", 6))

    def test_month_boundary(self):
        h = {"2026-02-28 23:45:00": 5.0, "2026-02-28 17:45:00": 4.0}
        self.assertTrue(rising(h, "2026-03-01", 6))


if __name__ == "__main__":
    unittest.main()
