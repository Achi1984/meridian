import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from day_ref import blocked  # noqa: E402

D = 20000 * 86400  # Tagesbeginn


class T(unittest.TestCase):
    def test_leer(self):
        self.assertFalse(blocked([], D + 100))

    def test_grenze_genau(self):
        self.assertTrue(blocked([(D + 10, -5.0)], D + 10))

    def test_knapp_darueber(self):
        self.assertFalse(blocked([(D + 10, -4.99)], D + 100))

    def test_erholung_bleibt_gesperrt(self):
        c = [(D + 10, -6.0), (D + 20, 10.0)]
        self.assertTrue(blocked(c, D + 30))

    def test_zukunft_ignoriert(self):
        self.assertFalse(blocked([(D + 50, -9.0)], D + 40))
        self.assertTrue(blocked([(D + 50, -9.0)], D + 50))

    def test_simultan_gruppiert(self):
        # einzeln wäre -6 zuerst, gruppiert netto -1: nicht gesperrt
        self.assertFalse(blocked([(D + 10, -6.0), (D + 10, 5.0)], D + 20))

    def test_unsortiert(self):
        c = [(D + 20, 10.0), (D + 10, -6.0)]
        self.assertTrue(blocked(c, D + 30))
        c = [(D + 20, -6.0), (D + 10, 10.0)]
        self.assertFalse(blocked(c, D + 30))

    def test_tageswechsel(self):
        c = [(D + 10, -6.0)]
        self.assertTrue(blocked(c, D + 86399))
        self.assertFalse(blocked(c, D + 86400))

    def test_vortag_zaehlt_nicht(self):
        self.assertFalse(blocked([(D - 1, -9.0), (D + 5, -1.0)], D + 10))


if __name__ == "__main__":
    unittest.main()
