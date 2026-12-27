import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from matched import matched


class MatchedTest(unittest.TestCase):
    def test_werte(self):
        q = [0.8, 0.9, 0.5, 1.0]
        f = [0.6, 0.7, 0.4, 0.9]
        r = matched(q, f)
        self.assertAlmostEqual(r[0], 0.8)
        self.assertAlmostEqual(r[1], 0.9 - 0.2)
        self.assertAlmostEqual(r[2], 0.5 - 0.2)
        self.assertAlmostEqual(r[3], 1.0 - (0.2 + 0.2 + 0.1) / 3)

    def test_untergrenze(self):
        r = matched([1.0, 0.3], [0.25, 0.25])
        self.assertEqual(r[0], 1.0)
        self.assertEqual(r[1], 0.25)

    def test_leer(self):
        self.assertEqual(matched([], []), [])

    def test_ungueltig(self):
        with self.assertRaises(ValueError):
            matched([0.5], [0.6])
        with self.assertRaises(ValueError):
            matched([0.5], [0.5, 0.5])
        with self.assertRaises(ValueError):
            matched([1.1], [0.5])

    def test_kein_zukunftseinfluss(self):
        q = [0.9, 0.8, 0.7, 0.95, 0.6, 1.0]
        f = [0.5, 0.6, 0.4, 0.9, 0.3, 0.8]
        full = matched(q, f)
        for n in range(1, len(q) + 1):
            self.assertEqual(matched(q[:n], f[:n]), full[:n])
        # Änderung ab Monat k ändert nur Ergebnisse ab k
        k = 3
        q2, f2 = q[:], f[:]
        q2[k], f2[k] = 1.0, 0.25
        alt = matched(q2, f2)
        self.assertEqual(alt[:k], full[:k])
        self.assertNotEqual(alt[k + 1], full[k + 1])


if __name__ == "__main__":
    unittest.main()
