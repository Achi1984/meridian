import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(__file__))
from fresh import fresh


class FreshTest(unittest.TestCase):
    def test_wert(self):
        # (5-1)*100/50*40/100 = 3.2 ; Gebühren 2*40*7/10000 = 0.056
        self.assertAlmostEqual(fresh([0, 1, 5], [100, 50, 80], 1, 2, 40, 7), 3.144)

    def test_bp14(self):
        self.assertAlmostEqual(fresh([0, 2], [10, 10], 0, 1, 50, 14), 1.0 - 0.14)

    def test_fehler(self):
        n, p = [0, 1, 2], [1, 1, 1]
        bad = [
            (n, [1, 1], 0, 1, 10, 7), (n, [1, 0, 1], 0, 1, 10, 7),
            (n, p, 1, 1, 10, 7), (n, p, -1, 1, 10, 7), (n, p, 0, 3, 10, 7),
            (n, p, 0, 1, 0, 7), (n, p, 0, 1, 51, 7), (n, p, 0, 1, 10, 8),
            ([0, float("nan"), 1], p, 0, 2, 10, 7), (n, [1, float("inf"), 1], 0, 1, 10, 7),
            (n, p, 0, 1, True, 7), (n, p, 0.0, 1, 10, 7), ([], [], 0, 1, 10, 7),
        ]
        for a in bad:
            with self.assertRaises(ValueError, msg=a):
                fresh(*a)


if __name__ == "__main__":
    unittest.main()
