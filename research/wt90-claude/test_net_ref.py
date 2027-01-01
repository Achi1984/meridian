import os
import sys
import unittest
from fractions import Fraction as F

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from net_ref import net  # noqa: E402


class NetTests(unittest.TestCase):
    def test_ohne_funding_ohne_kosten_long_short(self):
        for nom in (F(1, 100), F(3, 200)):
            self.assertEqual(net(100, 110, 1, [], 0, nom), nom * F(1, 10))
            self.assertEqual(net(100, 110, -1, [], 0, nom), -nom * F(1, 10))
            self.assertEqual(net(100, 90, -1, [], 0, nom), nom * F(1, 10))

    def test_kosten_je_seite_auf_umsatz(self):
        # qty = 0.01/100; Umsatz 100 + 110; cost 0.001
        r = net(F(100), F(110), 1, [], F(1, 1000), F(1, 100))
        self.assertEqual(r, F(1, 100) * F(1, 10) - F(1, 1000) * F(210, 100) * F(1, 100))
        # Kosten unabhängig von der Richtung
        s = net(F(100), F(110), -1, [], F(1, 1000), F(1, 100))
        self.assertEqual(r + s, -2 * F(1, 1000) * F(21, 1000))

    def test_funding_positive_rate_long_zahlt_short_erhaelt(self):
        carry = [(100, F(1, 1000)), (102, F(1, 1000))]
        nom = F(3, 200)
        summe = F(1, 1000) * (100 + 102) * nom / 100
        self.assertEqual(net(100, 100, 1, carry, 0, nom), -summe)
        self.assertEqual(net(100, 100, -1, carry, 0, nom), summe)

    def test_negative_rate_dreht_vorzeichen(self):
        carry = [(100, F(-1, 1000))]
        self.assertEqual(net(100, 100, 1, carry, 0, F(1, 100)), F(1, 1000) * F(1, 100))
        self.assertEqual(net(100, 100, -1, carry, 0, F(1, 100)), -F(1, 1000) * F(1, 100))

    def test_alles_zusammen_short(self):
        r = net(F(200), F(180), -1, [(F(190), F(1, 2000))], F(1, 2000), F(1, 100))
        qty = F(1, 100) / 200
        erwartet = 20 * qty + F(1, 2000) * 190 * qty - F(1, 2000) * 380 * qty
        self.assertEqual(r, erwartet)

    def test_float_und_vorgabe_einsatz(self):
        self.assertAlmostEqual(net(100.0, 101.0, 1, [], 0.0), 0.0001)

    def test_keine_rundung(self):
        self.assertNotEqual(net(3, 3.0000001, 1, [], 0), 0)

    def test_eingaben_pruefen(self):
        with self.assertRaises(ValueError):
            net(100, 110, 0, [], 0)
        with self.assertRaises(ValueError):
            net(0, 110, 1, [], 0)
        with self.assertRaises(ValueError):
            net(100, 110, 1, [], -0.1)
        with self.assertRaises(ValueError):
            net(100, 110, 1, [(0, 0.1)], 0)


if __name__ == "__main__":
    unittest.main()
