import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from reference import liquid  # noqa: E402

H = [("2026-01-0%d" % i, 10.0 * i, 20.0 * i) for i in range(1, 6)]  # Median 30/60


class LiquidTest(unittest.TestCase):
    def test_basic(self):
        self.assertTrue(liquid(H, "2026-01-10", 31, 61))
        self.assertFalse(liquid(H, "2026-01-10", 29, 61))
        self.assertFalse(liquid(H, "2026-01-10", 31, 59))

    def test_tie(self):
        self.assertTrue(liquid(H, "2026-01-10", 30, 60))

    def test_same_day_excluded(self):
        h = H[:4] + [("2026-01-10", 1000.0, 1000.0)]
        self.assertFalse(liquid(h, "2026-01-10", 100, 100))

    def test_future_ignored(self):
        h = H + [("2026-02-01", 1e9, 1e9)]
        self.assertTrue(liquid(h, "2026-01-10", 30, 60))
        h2 = H[:4] + [("2026-02-01", 1.0, 1.0)]
        self.assertFalse(liquid(h2, "2026-01-10", 99, 99))

    def test_min_pairs(self):
        self.assertFalse(liquid(H[:4], "2026-01-10", 99, 99))

    def test_invalid_pairs_dropped(self):
        h = H + [("2026-01-06", None, 5.0), ("2026-01-07", 0, 5.0),
                 ("2026-01-08", float("nan"), 5.0), ("2026-01-09", 5.0, float("inf")),
                 ("2026-01-09", -1.0, 5.0)]
        self.assertTrue(liquid(h, "2026-01-10", 30, 60))
        self.assertFalse(liquid(H[:4] + [("2026-01-06", None, 1.0)], "2026-01-10", 99, 99))

    def test_invalid_current(self):
        for v, d in [(None, 60), (30, None), (0, 60), (30, -1), (float("nan"), 60)]:
            self.assertFalse(liquid(H, "2026-01-10", v, d))

    def test_unsorted_history(self):
        self.assertTrue(liquid(list(reversed(H)), "2026-01-10", 30, 60))


if __name__ == "__main__":
    unittest.main()
