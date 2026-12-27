import math
import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from claude01 import split


class SplitTest(unittest.TestCase):
    def test_beispiel(self):
        f, e = split([1.0, 2.0, 3.0], [2.0, 4.0])
        self.assertAlmostEqual(f, 1 * (2 + 3) / 2)
        self.assertAlmostEqual(e, (2 - 3) * 5 / 2)

    def test_summe(self):
        a, b = [1.5, -2.0, 4.0, 0.5], [3.0, -1.0]
        self.assertAlmostEqual(sum(split(a, b)), sum(a) - sum(b))

    def test_symmetrie(self):
        a, b = [1.0, 2.0, 5.0], [-1.0, 3.0]
        fa, ea = split(a, b)
        fb, eb = split(b, a)
        self.assertAlmostEqual(fa, -fb)
        self.assertAlmostEqual(ea, -eb)

    def test_gleich(self):
        self.assertEqual(split([1.0, 2.0], [1.0, 2.0]), (0.0, 0.0))

    def test_ungueltig(self):
        for a, b in [([], [1.0]), ([1.0], []), ([float("nan")], [1.0]),
                     ([1.0], [math.inf]), ([True], [1.0]), (["x"], [1.0]),
                     (None, [1.0])]:
            with self.assertRaises(ValueError):
                split(a, b)


if __name__ == "__main__":
    unittest.main()
