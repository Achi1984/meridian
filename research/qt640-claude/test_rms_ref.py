import math
import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from rms_ref import rms  # noqa: E402


class RmsTest(unittest.TestCase):
    def test_basic(self):
        self.assertAlmostEqual(rms([(0.1, 1), (0.2, 3)]), math.sqrt((0.01 + 0.04) / 2))

    def test_zero_fills_excluded(self):
        self.assertAlmostEqual(rms([(0.1, 1), (0.25, 0)]), 0.1)

    def test_zero_weight_counts(self):
        self.assertAlmostEqual(rms([(0.0, 2), (0.2, 1)]), math.sqrt(0.04 / 2))

    def test_empty(self):
        self.assertEqual(rms([]), 0)
        self.assertEqual(rms([(0.2, 0)]), 0)

    def test_bounds_ok(self):
        self.assertAlmostEqual(rms([(0.25, 1)]), 0.25)

    def test_invalid(self):
        bad = [
            [(-0.01, 1)], [(0.26, 1)], [(float("nan"), 1)], [(float("inf"), 1)],
            [(0.1, -1)], [(0.1, 1.0)], [(0.1, True)], [(True, 1)], [("0.1", 1)],
            [(0.3, 0)], [(0.1,)], [None], 5, [(0.1, 1, 2)],
        ]
        for case in bad:
            with self.subTest(case=case):
                with self.assertRaises(ValueError):
                    rms(case)


if __name__ == "__main__":
    unittest.main()
