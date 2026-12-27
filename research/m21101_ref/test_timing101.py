import math
import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from timing101 import effects


class T(unittest.TestCase):
    def test_single_factors(self):
        self.assertEqual(effects([0, 0, 0, 0, 4, 4, 4, 4]), (4, 0, 0))
        self.assertEqual(effects([0, 0, 3, 3, 0, 0, 3, 3]), (0, 3, 0))
        self.assertEqual(effects([0, 1, 0, 1, 0, 1, 0, 1]), (0, 0, 1))

    def test_mixed_abs(self):
        self.assertEqual(effects([1, 2, 3, 5, -1, 0, 4, 4]), (1.5, 3.5, 1.0))

    def test_invalid(self):
        bad = [[1] * 7, [1] * 9, [1] * 7 + [math.nan], [1] * 7 + [math.inf],
               [1] * 7 + ["x"], [1] * 7 + [True], [1] * 7 + [None], 5]
        for b in bad:
            with self.assertRaises(ValueError):
                effects(b)


if __name__ == "__main__":
    unittest.main()
