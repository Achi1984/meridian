import math
import unittest

from ttf271 import trendeffizienz


class Gueltig(unittest.TestCase):
    def test_reiner_aufwaertstrend(self):
        self.assertAlmostEqual(trendeffizienz(range(100, 115)), 1.0)

    def test_reiner_abwaertstrend(self):
        self.assertAlmostEqual(trendeffizienz(range(114, 99, -1)), -1.0)

    def test_stillstand_ist_null(self):
        self.assertEqual(trendeffizienz([100.0] * 15), 0.0)

    def test_zickzack_ohne_nettoaenderung(self):
        self.assertEqual(trendeffizienz([100, 110] * 7 + [100]), 0.0)

    def test_handgerechneter_wert(self):
        k = [100, 102, 101] + [101] * 12  # netto 1, Summe 3
        self.assertAlmostEqual(trendeffizienz(k), 1 / 3)

    def test_nur_erster_und_letzter_zaehlen_fuer_netto(self):
        k = [100] * 7 + [120] + [100] * 7  # netto 0, Summe 40
        self.assertEqual(trendeffizienz(k), 0.0)

    def test_tuple_und_generator(self):
        self.assertAlmostEqual(trendeffizienz(tuple(range(1, 16))), 1.0)
        self.assertAlmostEqual(trendeffizienz(float(i) for i in range(1, 16)), 1.0)

    def test_wertebereich(self):
        k = [100, 90, 120, 80, 130, 70, 140, 60, 150, 50, 160, 40, 170, 30, 180]
        self.assertTrue(-1.0 <= trendeffizienz(k) <= 1.0)


class Ungueltig(unittest.TestCase):
    def test_falsche_laenge(self):
        for n in (0, 1, 14, 16):
            with self.assertRaises(ValueError):
                trendeffizienz([100.0] * n)

    def test_nan_und_inf(self):
        for schlecht in (math.nan, math.inf, -math.inf):
            k = [100.0] * 15
            k[7] = schlecht
            with self.assertRaises(ValueError):
                trendeffizienz(k)

    def test_null_und_negativ(self):
        for schlecht in (0, -1.0):
            k = [100.0] * 15
            k[0] = schlecht
            with self.assertRaises(ValueError):
                trendeffizienz(k)

    def test_falsche_typen(self):
        for schlecht in (None, "100", True, [1]):
            k = [100.0] * 15
            k[3] = schlecht
            with self.assertRaises(ValueError):
                trendeffizienz(k)

    def test_keine_folge(self):
        with self.assertRaises(ValueError):
            trendeffizienz(None)
        with self.assertRaises(ValueError):
            trendeffizienz(15)


if __name__ == "__main__":
    unittest.main()
