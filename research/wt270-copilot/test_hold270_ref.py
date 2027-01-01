import unittest

from hold270_ref import choose


class ChooseTests(unittest.TestCase):
    def test_empty_and_single_zero_or_negative_timestamp(self):
        self.assertEqual(choose([]), [])
        self.assertEqual(choose([(0, 0)]), [0])
        self.assertEqual(choose([(-2, -1), (0, 0)]), [0, 1])

    def test_exit_bar_and_duplicate_entries_are_occupied(self):
        rows = [(10, 20), (10, 10), (19, 19), (20, 20),
                (21, 21), (21, 22), (22, 22)]
        self.assertEqual(choose(rows), [0, 4, 6])

    def test_rejected_exit_does_not_extend_occupancy(self):
        self.assertEqual(choose([(1, 3), (2, 100), (4, 4), (5, 5)]),
                         [0, 2, 3])

    def test_position_remains_occupied_across_month_and_year(self):
        # 2026-12-31 23:00, 2027-01-01 00:00 and 01:00 UTC.
        dec = 1798758000000
        jan = 1798761600000
        hour = 3600000
        rows = [(dec, jan), (jan, jan), (jan + hour, jan + hour)]
        self.assertEqual(choose(rows), [0, 2])


if __name__ == "__main__":
    unittest.main()
