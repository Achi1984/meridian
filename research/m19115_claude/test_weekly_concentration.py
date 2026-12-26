import math
import unittest
from datetime import datetime, timedelta, timezone

from weekly_concentration import summarize, CUTOFF_MS


def ms(y, m, d, h=12):
    dt = datetime(y, m, 1, h, tzinfo=timezone.utc) + timedelta(days=d - 1)
    return int(dt.timestamp() * 1000)


class T(unittest.TestCase):
    def test_year_change(self):
        # 2020-12-31 und 2021-01-03 liegen beide in ISO 2020-W53
        r = summarize([(ms(2020, 12, 31), 1.0), (ms(2021, 1, 3), 2.0), (ms(2021, 1, 4), 5.0)], set())
        self.assertEqual(r["top"], [(2021, 1), (2020, 53)])
        self.assertEqual(r["total"], 8.0)
        self.assertIsNone(r["own"])

    def test_iso_year_differs(self):
        r = summarize([(ms(2024, 12, 30), 1.0)], set())
        self.assertEqual(r["top"], [(2025, 1)])

    def test_negative_weeks_and_own(self):
        tr = [(ms(2025, 1, 6 + 7 * i), v) for i, v in enumerate([10, -3, 8, 7, 6, 5, -9, 4])]
        r = summarize(tr, {(2025, 2), (2025, 3)})
        self.assertEqual(len(r["top"]), 5)
        self.assertEqual(r["own"], -3 - 9 + 4)
        self.assertEqual(r["total"], 28)
        self.assertEqual(r["common"], 28 - (10 - 3))

    def test_ties_earlier_first_and_same_time(self):
        tr = [(ms(2025, 1, 6 + 7 * i), 1.0) for i in range(7)]
        tr += [(ms(2025, 1, 6), 0.0), (ms(2025, 1, 6), 0.0)]
        r = summarize(tr, set())
        self.assertEqual(r["top"], [(2025, w) for w in range(2, 7)])
        self.assertEqual(r["own"], 2.0)

    def test_empty(self):
        r = summarize([], set())
        self.assertEqual((r["total"], r["own"], r["common"], r["top"]), (0, None, 0, []))

    def test_reject(self):
        for bad in [(True, 1.0), (1, True), (1, float("nan")), (1, math.inf),
                    (float("nan"), 1.0), (-1, 1.0), (CUTOFF_MS, 1.0), (1.5, 1.0), ("1", 1.0)]:
            with self.assertRaises(ValueError, msg=bad):
                summarize([bad], set())

    def test_cutoff_boundary(self):
        summarize([(CUTOFF_MS - 1, 1.0)], set())


if __name__ == "__main__":
    unittest.main()
