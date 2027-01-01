import itertools
import unittest
from datetime import datetime, timezone

from control_ref import expected


def utc(year, month, day, hour=0):
    return datetime(year, month, day, hour, tzinfo=timezone.utc).timestamp()


class TestControlRef(unittest.TestCase):
    def test_empty_none_and_all_kept(self):
        self.assertEqual(expected([]), 0)
        rows = [(0, "long", 3, False), (1, "long", -1, False)]
        self.assertEqual(expected(rows), 0)
        self.assertEqual(expected([(t, s, r, True) for t, s, r, _ in rows]), 2)

    def test_iso_year_week_and_side_are_distinct(self):
        rows = [
            (utc(2020, 12, 31), "long", 1, True),
            (utc(2021, 1, 3, 23), "long", 3, False),
            (utc(2021, 1, 3, 23), "short", 10, True),
            (utc(2021, 1, 4), "long", 100, True),
            (utc(2021, 1, 10, 23), "long", 200, False),
            (utc(2022, 1, 3), "long", 1000, True),
            (utc(2022, 1, 9), "long", 3000, False),
        ]
        self.assertEqual(expected(rows), 2 + 10 + 150 + 2000)

    def test_uniform_combinations_not_only_kept_values(self):
        values = [-4, 1, 5, 10]
        rows = [(0, "long", value, i < 2) for i, value in enumerate(values)]
        totals = [sum(selection) for selection in itertools.combinations(values, 2)]
        self.assertAlmostEqual(expected(rows), sum(totals) / len(totals))
        self.assertEqual(expected(rows), expected([
            (t, side, net, not keep) for t, side, net, keep in rows
        ]))

    def test_pre_epoch_and_week_boundary(self):
        rows = [(-1, -1, -3, True), (0, -1, 1, False),
                (utc(1970, 1, 5), -1, 9, True)]
        self.assertEqual(expected(rows), 8)


if __name__ == "__main__":
    unittest.main()
