import os, sys, unittest
from decimal import Decimal
from fractions import Fraction

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from signals import signals


class T(unittest.TestCase):
    def test_tief_vor_hoch(self):
        self.assertEqual(signals([100, 100, 100, 100, 104]), (True, True, True))
        self.assertEqual(signals([100, 99, 105, 103, 104]), (True, True, True))

    def test_hoch_vor_tief_nur_spanne(self):
        self.assertEqual(signals([104, 103, 100, 101, 102]), (False, True, False))

    def test_genau_drei_prozent_nicht_strikt(self):
        self.assertEqual(signals([100, 101, 103, 102, 103]), (False, False, False))
        self.assertEqual(signals([100, 100, 100, 100, 103]), (False, False, False))

    def test_knapp_ueber_drei_prozent_exakt(self):
        self.assertEqual(signals([10000, 10000, 10000, 10000, 10301]), (True, True, True))
        self.assertEqual(signals([Decimal("100"), 100, 100, 100, Decimal("103.0000001")]),
                         (True, True, True))

    def test_float_exaktheit(self):
        # 1.03 als float liegt knapp über 103/100; 100*1.03 ist exakt zu prüfen
        self.assertEqual(signals([1.0, 1.0, 1.0, 1.0, 1.03])[1], Fraction(1.03) / 1 - 1 > Fraction(3, 100))

    def test_gleichstand_erste_vorkommen(self):
        # Tief doppelt (Index 0 und 3), Hoch doppelt (Index 2 und 4): erstes Tief 0 < erstes Hoch 2
        self.assertEqual(signals([100, 102, 105, 100, 105]), (True, True, True))
        # Hoch zuerst (0), Tief erst danach, späteres Hoch zählt nicht
        self.assertEqual(signals([105, 100, 100, 100, 105]), (False, True, False))
        # Tief erstes Vorkommen 1, Hoch erstes Vorkommen 1? unmöglich; Hoch bei 2
        self.assertEqual(signals([101, 100, 105, 100, 105]), (True, True, True))

    def test_alle_gleich(self):
        self.assertEqual(signals([5, 5, 5, 5, 5]), (False, False, False))

    def test_endpunkt_ohne_spanne_reihenfolge(self):
        self.assertEqual(signals([100, 110, 90, 100, 104]), (False, True, True))
        self.assertEqual(signals([100, 90, 110, 100, 90]), (True, True, False))

    def test_endpunkt_gleichstand(self):
        self.assertEqual(signals([100, 100, 100, 100, 103])[2], False)

    def test_fallend(self):
        self.assertEqual(signals([110, 108, 105, 102, 100]), (False, True, False))

    def test_eingabe_fehler(self):
        for bad in ([1] * 4, [1] * 6, [1, 1, 1, 1, 0], [1, 1, 1, 1, -1],
                    [1, 1, 1, 1, float("nan")], [1, 1, 1, 1, float("inf")],
                    [1, 1, 1, 1, True], [1, 1, 1, 1, "1"], [1, 1, 1, 1, None]):
            with self.assertRaises((ValueError, TypeError), msg=bad):
                signals(bad)

    def test_rueckgabe_bool(self):
        r = signals([1, 2, 3, 4, 5])
        self.assertIsInstance(r, tuple)
        self.assertTrue(all(type(x) is bool for x in r))


if __name__ == "__main__":
    unittest.main()
