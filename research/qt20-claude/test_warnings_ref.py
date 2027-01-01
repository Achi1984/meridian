import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from warnings_ref import counts  # noqa: E402


class CountsTest(unittest.TestCase):
    def test_leer_und_ein_wert(self):
        self.assertEqual(counts([]), (0, 0, 0, 0, 0))
        self.assertEqual(counts([100.0]), (0, 0, 0, 0, 0))

    def test_ohne_warnung(self):
        self.assertEqual(counts([100, 101, 100, 102]), (3, 1, 0, 0, 0))

    def test_genau_fuenf_prozent_warnt(self):
        # Schluss 95 bei Maximum 100 -> exakt 5 %; nächstes Intervall gewarnt.
        self.assertEqual(counts([100, 95, 90]), (2, 2, 1, 1, 0))
        self.assertEqual(counts([100, 95, 96]), (2, 1, 1, 0, 1))

    def test_knapp_darunter_warnt_nicht(self):
        self.assertEqual(counts([100, 95.01, 90]), (2, 2, 0, 0, 0))

    def test_ohne_rundung_float_grenze(self):
        # 0.95 als float liegt knapp unter 19/20 -> Drawdown minimal > 5 %.
        self.assertEqual(counts([1.0, 0.95, 1.0])[2], 1)
        # 1.05 als float liegt über 21/20: 1 - 1/1.05.. < 5 %, exakt geprüft.
        self.assertEqual(counts([1.05, 1.0, 1.0])[2], 0)

    def test_maximum_bisher_und_erholung(self):
        # Peak 100, Fall auf 90 (gewarnt ab dort), Erholung auf 96 (4 %) beendet die Warnung,
        # 100 ohne Drawdown.
        self.assertEqual(counts([100, 90, 96, 100, 99]), (4, 2, 1, 0, 1))

    def test_nullertrag_gewarnt(self):
        self.assertEqual(counts([100, 90, 90]), (2, 1, 1, 0, 0))

    def test_ungueltige_eingaben(self):
        for bad in ([0, 1], [-1, 2], [1, float("nan")], [1, float("inf")]):
            with self.assertRaises(ValueError):
                counts(bad)
        with self.assertRaises(TypeError):
            counts([1, "2"])


if __name__ == "__main__":
    unittest.main()
