import unittest
from decimal import Decimal as D
from pathlib import Path

import risikonormierung as r

CSV = Path(__file__).with_name("auszug-2898.csv")


class T(unittest.TestCase):
    def setUp(self):
        self.rows = r.lade(CSV)
        self.ps = r.paare(self.rows)

    def test_zeilen_und_paare(self):
        self.assertEqual(len(self.rows), 16)
        self.assertEqual(len(self.ps), 8)

    def test_norm_exakt(self):
        self.assertEqual(r.norm(D("10"), D("5")), D("10"))
        self.assertEqual(r.norm(D("8"), D("20")), D("2"))
        self.assertEqual(r.expo(D("10")), D("0.5"))

    def test_vol_null_fehler(self):
        with self.assertRaises(ValueError):
            r.norm(D(1), D(0))
        with self.assertRaises(ValueError):
            r.expo(D(-1))

    def test_bekannte_werte(self):
        p = self.ps[0]  # early base lag1
        self.assertEqual(r.q(p["m81"], 3), "5.293")
        self.assertEqual(r.q(p["m134"], 3), "7.838")
        self.assertEqual(r.q(p["delta"], 3), "2.545")
        self.assertEqual(r.q(p["e81"], 3), "0.485")
        self.assertEqual(r.q(p["e134"], 3), "0.928")

    def test_delta_positiv_in_allen_paaren(self):
        self.assertTrue(all(p["delta"] > 0 for p in self.ps))

    def test_delta_konsistent(self):
        for p in self.ps:
            self.assertEqual(p["delta"], p["m134"] - p["m81"])

    def test_kein_float(self):
        for p in self.ps:
            for k in ("m81", "m134", "delta", "e81", "e134"):
                self.assertIsInstance(p[k], D)


if __name__ == "__main__":
    unittest.main()
