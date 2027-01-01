import unittest
from decimal import Decimal as D

from gold_sizing import Gesperrt, max_nominal, size_lots


class Nominal(unittest.TestCase):
    def test_kleines_konto_40_prozent(self):
        self.assertEqual(max_nominal("50000"), D("20000"))

    def test_grosses_konto_kappe(self):
        self.assertEqual(max_nominal("1000000"), D("40000"))

    def test_grenze_genau_100000(self):
        self.assertEqual(max_nominal("100000"), D("40000"))

    def test_risikogrenze_entspricht_40_prozent_ohne_hebel(self):
        bal = D("12345.67")
        self.assertEqual(bal * D("0.006") / D("0.015"), bal * D("0.4"))
        self.assertEqual(max_nominal(bal), bal * D("0.4"))

    def test_float_und_fehlend_gesperrt(self):
        for bad in (None, 0.4, "0", "-5", "abc", "NaN", "Infinity"):
            with self.assertRaises(Gesperrt):
                max_nominal(bad)


class Lots(unittest.TestCase):
    def test_abrunden(self):
        # 20000 / (2000*100) = 0.1
        r = size_lots("50000", "2000", "100", "0.01", "0.01")
        self.assertEqual(r.lots, D("0.10"))
        # 20000 / (2300*100) = 0.0869... -> 0.08
        r = size_lots("50000", "2300", "100", "0.01", "0.01")
        self.assertEqual(r.lots, D("0.08"))
        self.assertTrue(r.handelbar)

    def test_kein_aufrunden_auf_mindestlot(self):
        r = size_lots("1000", "2000", "100", "0.01", "0.01")  # 400/200000=0.002
        self.assertFalse(r.handelbar)
        self.assertEqual(r.lots, 0)

    def test_mindestlot_groesser_als_schritt(self):
        r = size_lots("50000", "2300", "100", "0.01", "0.10")  # 0.08 < 0.10
        self.assertFalse(r.handelbar)

    def test_grosser_schritt(self):
        r = size_lots("1000000", "2000", "100", "0.5", "0.5")  # 0.2 -> 0
        self.assertFalse(r.handelbar)

    def test_nominal_nie_ueber_grenze(self):
        r = size_lots("50000", "2300", "100", "0.01", "0.01")
        self.assertLessEqual(r.lots * D("2300") * D("100"), r.nominal_usd)

    def test_fehlende_einheiten_sperren(self):
        for args in (
            ("50000", "2000", None, "0.01", "0.01"),
            ("50000", "2000", "0", "0.01", "0.01"),
            ("50000", None, "100", "0.01", "0.01"),
            ("50000", "2000", "100", None, "0.01"),
            ("50000", "2000", "100", "0.01", None),
            ("50000", "2000", 100.0, "0.01", "0.01"),
        ):
            with self.assertRaises(Gesperrt):
                size_lots(*args)


if __name__ == "__main__":
    unittest.main()
