import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from ttf251 import accumulation_signal  # noqa: E402


def make():
    """21 synthetische Kerzen; vorige 7 breit/leise, letzte 7 eng/laut."""
    rows = []
    for i in range(21):
        if i < 7:
            rows.append([110.0, 100.0, 105.0, 100.0, 50.0])
        elif i < 14:
            rows.append([120.0, 100.0, 110.0, 100.0, 50.0])
        else:
            rows.append([110.0, 105.0, 108.0, 200.0, 120.0])
    return rows


class T(unittest.TestCase):
    def test_gueltig(self):
        self.assertTrue(accumulation_signal(make()))

    def test_tuple_eingabe(self):
        self.assertTrue(accumulation_signal([tuple(r) for r in make()]))

    def test_umsatz_gleichstand(self):
        r = make()
        for i in range(14, 21):
            r[i][3] = 100.0
            r[i][4] = 80.0
        self.assertFalse(accumulation_signal(r))

    def test_umsatz_geringer(self):
        r = make()
        for i in range(14, 21):
            r[i][3] = 50.0
            r[i][4] = 40.0
        self.assertFalse(accumulation_signal(r))

    def test_spanne_gleichstand(self):
        r = make()
        for i in range(14, 21):
            r[i][0], r[i][1], r[i][2] = 120.0, 100.0, 110.0
        self.assertFalse(accumulation_signal(r))

    def test_spanne_groesser(self):
        r = make()
        r[15][0] = 130.0
        self.assertFalse(accumulation_signal(r))

    def test_kaufanteil_gleichstand(self):
        r = make()
        for i in range(14, 21):
            r[i][4] = 100.0
        self.assertFalse(accumulation_signal(r))

    def test_kaufanteil_knapp_ueber(self):
        r = make()
        for i in range(14, 21):
            r[i][4] = 100.5
        self.assertTrue(accumulation_signal(r))

    def test_schluss_gleich_maximum(self):
        r = make()  # vorige 20 Hochs: Maximum 120
        r[20] = [120.0, 105.0, 120.0, 200.0, 120.0]  # Spanne 120/105 < 1,2
        self.assertTrue(accumulation_signal(r))

    def test_schluss_ueber_maximum(self):
        r = make()
        for i in range(7, 14):
            r[i][0] = 115.0  # Maximum der vorigen Hochs 115, Spanne prev 1,15
        r[20] = [116.0, 105.0, 116.0, 200.0, 120.0]  # Spanne 116/105 < 1,15
        self.assertFalse(accumulation_signal(r))
        r[20] = [115.0, 105.0, 115.0, 200.0, 120.0]
        self.assertTrue(accumulation_signal(r))

    def test_falsche_anzahl(self):
        for n in (0, 20, 22):
            with self.assertRaises(ValueError):
                accumulation_signal(make()[:1] * n)

    def test_kein_iterable(self):
        for bad in (None, 5, "x" * 21):
            with self.assertRaises(ValueError):
                accumulation_signal(bad)

    def test_falsche_kerze(self):
        for bad in ([1, 2, 3], "abcde", None):
            r = make()
            r[3] = bad
            with self.assertRaises(ValueError):
                accumulation_signal(r)

    def test_nan_inf_bool_text(self):
        for bad in (float("nan"), float("inf"), True, "1"):
            r = make()
            r[5][2] = bad
            with self.assertRaises(ValueError):
                accumulation_signal(r)

    def test_inkonsistent(self):
        cases = [(0, 0, 90.0), (0, 1, 120.0), (2, 2, 200.0), (3, 3, -1.0),
                 (4, 4, 999.0), (1, 1, 0.0)]
        for i, j, v in cases:
            r = make()
            r[i][j] = v
            with self.assertRaises(ValueError):
                accumulation_signal(r)


if __name__ == "__main__":
    unittest.main()
