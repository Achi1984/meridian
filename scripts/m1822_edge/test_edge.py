import os
import sys
import unittest
from datetime import datetime
from zoneinfo import ZoneInfo

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from edge import classify, datum_erlaubt  # noqa: E402


class T(unittest.TestCase):
    def test_single(self):
        self.assertEqual(classify(1, None, None), "single")
        self.assertEqual(classify(1, 0.0, []), "single")

    def test_missing_breadth(self):
        self.assertEqual(classify(4, None, [(0, 1)]), "missing")

    def test_wave_grenze(self):
        self.assertEqual(classify(4, 0.20, [(0, 1), (1, 2)]), "wave")
        self.assertEqual(classify(4, 0.21, [(0, 1), (1, 2)]), "cluster")

    def test_n_bis_3_ignoriert_breite(self):
        self.assertEqual(classify(3, None, [(0, 1)]), "cluster")
        self.assertEqual(classify(3, 0.0, [(0, 1)]), "cluster")

    def test_edges_none(self):
        self.assertEqual(classify(2, 0.5, None), "missing")
        self.assertEqual(classify(5, 0.5, None), "missing")

    def test_n2(self):
        self.assertEqual(classify(2, None, [(0, 1)]), "cluster")
        self.assertEqual(classify(2, None, []), "mixed")

    def test_leere_kanten_gueltig(self):
        self.assertEqual(classify(5, 0.5, []), "mixed")

    def test_indirekt(self):
        self.assertEqual(classify(4, 0.5, [(0, 1), (1, 2)]), "cluster")

    def test_hälfte_genau(self):
        self.assertEqual(classify(4, 0.5, [(0, 1), (2, 3)]), "cluster")

    def test_unter_haelfte(self):
        self.assertEqual(classify(5, 0.5, [(0, 1), (2, 3)]), "mixed")
        self.assertEqual(classify(6, 0.5, [(0, 1), (2, 3), (4, 5)]), "mixed")

    def test_duplikate_selbstkante(self):
        self.assertEqual(classify(4, 0.5, [(0, 0), (1, 1)]), "mixed")
        self.assertEqual(classify(2, 0.5, [(0, 1), (1, 0)]), "cluster")

    def test_ungueltig(self):
        with self.assertRaises(ValueError):
            classify(3, 0.5, [(0, 3)])
        with self.assertRaises(ValueError):
            classify(0, 0.5, [])

    def test_datum(self):
        self.assertTrue(datum_erlaubt(datetime(2026, 12, 31, 23, 59, tzinfo=ZoneInfo("Europe/Vienna"))))
        self.assertFalse(datum_erlaubt(datetime(2027, 1, 1, 0, 0, tzinfo=ZoneInfo("Europe/Vienna"))))


if __name__ == "__main__":
    unittest.main()
