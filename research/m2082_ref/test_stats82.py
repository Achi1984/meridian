import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from stats82 import stats


class Stats82Test(unittest.TestCase):
    def test_gemischt(self):
        self.assertEqual(stats([2.0, -1.0, 0.0, 3.5, -0.5, 0]), (2, 2, 2, 5.5, -1.5, 4.0))

    def test_leer(self):
        self.assertEqual(stats([]), (0, 0, 0, 0.0, 0.0, 0.0))

    def test_nur_nullen(self):
        self.assertEqual(stats([0.0, -0.0]), (0, 0, 2, 0.0, 0.0, 0.0))

    def test_nur_verluste_vorzeichen(self):
        r = stats([-1, -2])
        self.assertEqual(r, (0, 2, 0, 0.0, -3.0, -3.0))

    def test_genauigkeit(self):
        r = stats([0.1] * 10 + [-0.1] * 10)
        self.assertEqual(r[5], 0.0)

    def test_nicht_endlich(self):
        for bad in (float("nan"), float("inf"), -float("inf"), None, "1", True):
            with self.assertRaises(ValueError):
                stats([1.0, bad])


if __name__ == "__main__":
    unittest.main()
