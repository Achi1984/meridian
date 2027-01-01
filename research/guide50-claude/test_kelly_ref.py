import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from kelly_ref import weight


class KellyRef(unittest.TestCase):
    def test_vor_30_faellen_null(self):
        self.assertEqual(weight([0.01] * 29), 0.0)
        self.assertEqual(weight([]), 0.0)

    def test_ab_30_faellen_gedeckelt(self):
        self.assertEqual(weight([0.01] * 30), 0.03)

    def test_ungedeckelt(self):
        r = [0.101, -0.1] * 15
        m = sum(r) / 30
        q = sum(x * x for x in r) / 30
        self.assertLess(0.25 * m / q, 0.03)
        self.assertAlmostEqual(weight(r), 0.25 * m / q)

    def test_negativer_mittelwert(self):
        self.assertEqual(weight([-0.01] * 30), 0.0)

    def test_nullnenner(self):
        self.assertEqual(weight([0.0] * 30), 0.0)

    def test_nichtendlich(self):
        with self.assertRaises(ValueError):
            weight([0.01] * 29 + [float("nan")])


if __name__ == "__main__":
    unittest.main()
