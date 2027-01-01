import math
import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from kelly_ref import weight


class KellyRefTest(unittest.TestCase):
    def test_zu_wenig_beobachtungen(self):
        self.assertEqual(weight([0.05] * 29), 0.0)
        self.assertEqual(weight([]), 0.0)

    def test_nichtpositiver_mittelwert(self):
        self.assertEqual(weight([0.1, -0.1] * 20), 0.0)
        self.assertEqual(weight([-0.01] * 40), 0.0)

    def test_grenze_30_aktiv(self):
        self.assertGreater(weight([0.02, -0.01] * 15), 0.0)

    def test_cap(self):
        self.assertEqual(weight([0.1, -0.05] * 50), 0.01)

    def test_schwaches_signal_unter_cap(self):
        r = [0.5, -0.49] * 100
        w = weight(r)
        self.assertTrue(0.0 < w < 0.01)

    def test_bisektion_gegen_gitter(self):
        r = [0.3, -0.2] * 20
        best = max((i / 10000 for i in range(10001)),
                   key=lambda f: sum(math.log(1 + f * x) for x in r))
        expected = best / 4 * 40 / 70
        self.assertAlmostEqual(weight(r), min(0.01, expected), places=9)
        # Gitter trifft den analytischen Kelly-Anteil 5/6
        self.assertAlmostEqual(best, 5 / 6, places=3)

    def test_totalverlust_und_f_eins(self):
        r = [-1.0] + [0.5] * 59
        self.assertTrue(0.0 < weight(r) <= 0.01)
        self.assertEqual(weight([0.5] * 40), 0.01)

    def test_ungueltig(self):
        for bad in ([-1.1] * 30, [math.nan] * 30, [math.inf] * 30):
            with self.assertRaises(ValueError):
                weight(bad)


if __name__ == "__main__":
    unittest.main()
