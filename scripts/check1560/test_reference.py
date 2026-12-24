import math
import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from reference import residual  # noqa: E402


class ResidualTest(unittest.TestCase):
    def test_k_null_ist_summe(self):
        self.assertEqual(residual([5, -2, 3], 0), 6)

    def test_entfernt_groesste_gewinne(self):
        self.assertEqual(residual([10, 5, 1, -4], 1), 2)
        self.assertEqual(residual([10, 5, 1, -4], 2), -3)

    def test_verluste_bleiben(self):
        self.assertEqual(residual([-1, -2, 3], 5), -3)

    def test_nullen_werden_nicht_entfernt(self):
        self.assertEqual(residual([0, 0, 2], 2), 0)

    def test_leer(self):
        self.assertEqual(residual([], 3), 0)

    def test_gleiche_werte(self):
        self.assertEqual(residual([4, 4, 4], 2), 4)

    def test_eingabe_unveraendert(self):
        data = [3, 1, -1]
        residual(data, 1)
        self.assertEqual(data, [3, 1, -1])

    def test_ungueltiges_k(self):
        for k in (-1, 1.5, True, "1", None):
            with self.assertRaises(ValueError):
                residual([1], k)

    def test_nicht_endlich(self):
        for bad in (math.nan, math.inf, -math.inf, "x", True):
            with self.assertRaises(ValueError):
                residual([1, bad], 1)


if __name__ == "__main__":
    unittest.main()
