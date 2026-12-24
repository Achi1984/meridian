import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from reference import funding  # noqa: E402

A, P, END, PART = 1000.0, 100.0, 1000, 500  # Menge 10


class FundingTest(unittest.TestCase):
    def test_leer(self):
        self.assertEqual(funding(A, P, END, None, []), 0.0)

    def test_short_erhaelt_bei_positiver_rate(self):
        self.assertAlmostEqual(funding(A, P, END, None, [(100, 0.001, 110.0)]), 1.1)

    def test_negative_rate_kostet(self):
        self.assertAlmostEqual(funding(A, P, END, None, [(100, -0.001, 100.0)]), -1.0)

    def test_ohne_partial_volle_menge_bis_end(self):
        self.assertAlmostEqual(funding(A, P, END, None, [(1, 0.001, 100.0), (END, 0.001, 100.0)]), 2.0)

    def test_grenze_end_inklusive(self):
        self.assertAlmostEqual(funding(A, P, END, PART, [(END, 0.001, 100.0)]), 0.5)

    def test_grenze_ms_null_ungueltig(self):
        with self.assertRaises(ValueError):
            funding(A, P, END, None, [(0, 0.001, 100.0)])

    def test_nach_end_ungueltig(self):
        with self.assertRaises(ValueError):
            funding(A, P, END, None, [(END + 1, 0.001, 100.0)])

    def test_partial_genau_volle_menge(self):
        self.assertAlmostEqual(funding(A, P, END, PART, [(PART, 0.001, 100.0)]), 1.0)

    def test_partial_strikt_danach_halbe_menge(self):
        self.assertAlmostEqual(funding(A, P, END, PART, [(PART + 1, 0.001, 100.0)]), 0.5)

    def test_partial_vor_grenze_voll(self):
        self.assertAlmostEqual(funding(A, P, END, PART, [(PART - 1, 0.001, 100.0)]), 1.0)

    def test_partial_gleich_end(self):
        self.assertAlmostEqual(funding(A, P, END, END, [(END, 0.001, 100.0)]), 1.0)

    def test_partial_null_alles_halb(self):
        self.assertAlmostEqual(funding(A, P, END, 0, [(1, 0.001, 100.0)]), 0.5)

    def test_partial_ausserhalb_ungueltig(self):
        for bad in (-1, END + 1):
            with self.assertRaises(ValueError):
                funding(A, P, END, bad, [])

    def test_summe_gemischt(self):
        pay = [(100, 0.001, 100.0), (PART, -0.0005, 100.0), (PART + 1, 0.001, 120.0)]
        self.assertAlmostEqual(funding(A, P, END, PART, pay), 1.0 - 0.5 + 0.6)

    def test_ungueltige_eingaben(self):
        with self.assertRaises(ValueError):
            funding(0, P, END, None, [])
        with self.assertRaises(ValueError):
            funding(A, 0, END, None, [])
        with self.assertRaises(ValueError):
            funding(A, P, 0, None, [])


if __name__ == "__main__":
    unittest.main()
