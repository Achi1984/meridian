import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from kelly_ref import weight  # noqa: E402


class KellyRefTest(unittest.TestCase):
    def test_zu_wenige_faelle(self):
        self.assertEqual(weight([0.01] * 29), 0)
        self.assertEqual(weight([]), 0)

    def test_genau_30_faelle_gedeckelt(self):
        self.assertEqual(weight([0.01] * 30), 0.03)

    def test_ungedeckelt(self):
        r = [0.5] * 15 + [-0.48] * 15
        m1 = sum(r) / 30
        m2 = sum(x * x for x in r) / 30
        self.assertAlmostEqual(weight(r), 0.25 * m1 / m2)
        self.assertLess(weight(r), 0.03)

    def test_negativer_mittelwert(self):
        self.assertEqual(weight([-0.01] * 30), 0)

    def test_nullnenner(self):
        self.assertEqual(weight([0.0] * 30), 0)

    def test_iterator(self):
        self.assertEqual(weight(iter([0.01] * 30)), 0.03)


if __name__ == "__main__":
    unittest.main()
