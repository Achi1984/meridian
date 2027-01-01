import unittest

from alert_ref import first


class FirstAlarmTest(unittest.TestCase):
    def test_rounds_up_strictly_for_both_sides(self):
        self.assertEqual(first(0, 5400, 1, [(1801, -1)]), 3600)
        self.assertEqual(first(0, 5400, -1, [(1800, 1)]), 3600)
        self.assertEqual(first(-2000, 1, 1, [(-1800, -1)]), 0)

    def test_event_and_alarm_interval_boundaries_are_exclusive(self):
        self.assertIsNone(first(100, 3600, 1, [(100, -1), (3600, -1)]))
        self.assertIsNone(first(0, 3600, 1, [(1800, -1)]))
        self.assertIsNone(first(0, 3500, 1, [(1800, -1)]))
        self.assertEqual(first(0, 3601, 1, [(1800, -1)]), 3600)

    def test_ignores_same_direction_and_empty_events(self):
        self.assertIsNone(first(0, 5400, 1, [(1, 1)]))
        self.assertIsNone(first(0, 5400, -1, [(1, -1)]))
        self.assertIsNone(first(0, 5400, 1, []))

    def test_returns_earliest_alarm_for_unsorted_events(self):
        self.assertEqual(first(0, 9000, 1, [(5500, -1), (1, -1), (2000, -1)]), 1800)


if __name__ == "__main__":
    unittest.main()
