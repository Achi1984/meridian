import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from path_ref import path


class PathTest(unittest.TestCase):
    def test_leer(self):
        self.assertEqual(path([]), [])

    def test_ohne_kollision(self):
        rows = [(0, 2, 2, 1), (3, 5, 2, 1)]
        self.assertEqual(path(rows), [0, 1])

    def test_kollision_erste_gewinnt(self):
        rows = [(0, 5, 2, 1), (3, 6, 2, 1), (6, 7, 2, 1)]
        self.assertEqual(path(rows), [0, 2])

    def test_exit_einschliesslich(self):
        self.assertEqual(path([(0, 4, 2, 1), (4, 6, 2, 1), (5, 6, 2, 1)]), [0, 2])

    def test_gleichheit_sperrt(self):
        self.assertEqual(path([(0, 1, 5, 5)]), [])

    def test_btc_sperre_gibt_sofort_frei(self):
        rows = [(0, 9, 1, 2), (1, 3, 2, 1)]
        self.assertEqual(path(rows), [1])

    def test_gesperrte_zeile_belegt_nicht(self):
        rows = [(0, 3, 2, 1), (1, 2, 1, 1), (4, 5, 2, 1)]
        self.assertEqual(path(rows), [0, 2])

    def test_gleicher_start_nach_kollision(self):
        rows = [(2, 2, 2, 1), (2, 3, 2, 1), (3, 4, 2, 1)]
        self.assertEqual(path(rows), [0, 2])

    def test_ungueltige_eingaben(self):
        with self.assertRaises(ValueError):
            path([(0, 1, 0, 1)])
        with self.assertRaises(ValueError):
            path([(3, 1, 2, 1)])


if __name__ == "__main__":
    unittest.main()
