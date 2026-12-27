import math
import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from claude151 import weight


class WeightTest(unittest.TestCase):
    def test_target_binds(self):
        self.assertAlmostEqual(weight(100, 100, 0, 0.5), 0.5)

    def test_limit_binds(self):
        self.assertAlmostEqual(weight(100, 100, 50, 1), 0.3)

    def test_floor_zero(self):
        self.assertEqual(weight(100, 10, 100, 1), 0.0)

    def test_boundaries(self):
        self.assertEqual(weight(0, 1, 0, 1), 0.4)
        self.assertEqual(weight(10, 5, 6, 0), 0.0)

    def test_invalid(self):
        bad = [
            (-1, 1, 0, 0.5), (1, 0, 0, 0.5), (1, -1, 0, 0.5),
            (1, 1, -0.1, 0.5), (1, 1, 2, 0.5), (1, 1, 0, -0.1), (1, 1, 0, 1.1),
            (math.nan, 1, 0, 0.5), (1, math.inf, 0, 0.5),
            (1, 1, math.nan, 0.5), (1, 1, 0, math.inf), ("1", 1, 0, 0.5),
            (True, 1, 0, 0.5), (None, 1, 0, 0.5),
        ]
        for args in bad:
            with self.subTest(args=args), self.assertRaises(ValueError):
                weight(*args)


if __name__ == "__main__":
    unittest.main()
