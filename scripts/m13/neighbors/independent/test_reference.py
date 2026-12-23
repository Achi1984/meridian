import math
import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from reference import change  # noqa: E402


def grid(step=5, end=100, v=100.0):
    return {t: v for t in range(0, end + 1, step)}


class ChangeTest(unittest.TestCase):
    def test_basic(self):
        # exit 36 -> limit 30 -> neu 30, alt 15
        p = {15: 100.0, 30: 110.0, 35: 999.0}
        self.assertAlmostEqual(change(p, 36), 10.0)

    def test_grid_floor_and_boundaries(self):
        p = {10: 200.0, 25: 100.0, 20: 1.0, 30: 1.0}
        # exit 31 -> limit 25 -> neu 25, alt 10
        self.assertAlmostEqual(change(p, 31), -50.0)
        # exit 30 -> limit 24 -> neu 20, alt 5 (fehlt)
        self.assertIsNone(change(p, 30))
        # exit 32 -> limit 26 -> neu 25
        self.assertAlmostEqual(change(p, 32), -50.0)
        # exit 36 -> neu 30 (nicht 35), alt 15 fehlt
        self.assertIsNone(change(p, 36))

    def test_no_lookback_or_fill(self):
        self.assertIsNone(change({14: 100.0, 29: 110.0}, 36))
        self.assertIsNone(change({15: 100.0}, 36))
        self.assertIsNone(change({}, 36))

    def test_future_points_ignored(self):
        p = {15: 100.0, 30: 120.0, 35: 1.0, 40: 1.0}
        self.assertAlmostEqual(change(p, 36), 20.0)

    def test_exit_invalid(self):
        p = grid()
        self.assertIsNone(change(p, None))
        self.assertIsNone(change(p, 20.0))
        self.assertIsNone(change(p, True))
        self.assertIsNone(change(p, 10))  # alt < 0

    def test_bad_values(self):
        for bad in (0, -1.0, float("nan"), float("inf"), None, "5", True):
            p = {15: 100.0, 30: 110.0}
            p[30] = bad
            self.assertIsNone(change(p, 36), repr(bad))
            p = {15: bad, 30: 110.0}
            self.assertIsNone(change(p, 36), repr(bad))

    def test_negative_or_bad_time(self):
        self.assertIsNone(change({-5: 1.0, 15: 100.0, 30: 110.0}, 36))
        self.assertIsNone(change({"15": 100.0, 30: 110.0}, 36))
        self.assertIsNone(change({15.0: 100.0, 30: 110.0}, 36))

    def test_not_dict(self):
        self.assertIsNone(change(None, 36))
        self.assertIsNone(change([(15, 1.0)], 36))

    def test_zero_change(self):
        self.assertEqual(change({15: 5, 30: 5}, 36), 0.0)


if __name__ == "__main__":
    unittest.main()
