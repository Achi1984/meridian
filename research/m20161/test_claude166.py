import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from claude166 import describe  # noqa: E402


class DescribeTest(unittest.TestCase):
    def test_basic(self):
        v = [-1.0] * 96
        v[0], v[1], v[2], v[3] = 1, 3, 3, 0
        v[10:13] = [2, 2, 2]
        self.assertEqual(describe(v), (3, 30, 45, -1.0))

    def test_first_and_last_bounds(self):
        self.assertEqual(describe([1] * 96), (1, 15, 1440, 1))
        v = [0] * 96
        v[95] = 5
        self.assertEqual(describe(v), (5, 1440, 15, 5))

    def test_zero_ends_streak(self):
        v = [1] * 96
        v[50] = 0
        self.assertEqual(describe(v)[2], 50 * 15)

    def test_all_negative(self):
        self.assertEqual(describe([-2] * 96), (-2, 15, 0, -2))

    def test_invalid(self):
        for bad in ([1] * 95, [1] * 97, [1] * 95 + [float("nan")],
                    [1] * 95 + [float("inf")], [1] * 95 + ["1"],
                    [1] * 95 + [None], [1] * 95 + [True], 5, None):
            with self.assertRaises(ValueError):
                describe(bad)


if __name__ == "__main__":
    unittest.main()
