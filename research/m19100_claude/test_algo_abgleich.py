import unittest
from decimal import Decimal as D
from algo_abgleich import Eintrag as E, abgleich, AbgleichFehler, SPERRE_MS


class T(unittest.TestCase):
    def test_paarung_und_netto(self):
        r = abgleich([E("A", 1000, D("10.5")), E("B", 1000, D("-2"))],
                     [E("A", 1000, D("9.5")), E("B", 1000, D("-1"))])
        self.assertEqual(len(r.paare), 2)
        self.assertEqual(r.netto_differenz_usdt, D("0"))

    def test_gleiche_zeit_anderes_konto_keine_falschpaarung(self):
        r = abgleich([E("A", 1000, D(1))], [E("B", 1000, D(1))])
        self.assertEqual((len(r.paare), len(r.offen), len(r.fehlend)), (0, 1, 1))
        self.assertEqual(r.netto_differenz_usdt, D(0))

    def test_ein_ms_abweichung_keine_paarung(self):
        r = abgleich([E("A", 1000, D(1))], [E("A", 1001, D(1))])
        self.assertEqual((len(r.paare), len(r.offen), len(r.fehlend)), (0, 1, 1))

    def test_offen_und_fehlend_getrennt(self):
        r = abgleich([E("A", 1, D(5)), E("A", 2, D(3))], [E("A", 2, D(4)), E("A", 3, D(7))])
        self.assertEqual([e.signal_ms for e in r.offen], [1])
        self.assertEqual([e.signal_ms for e in r.fehlend], [3])
        self.assertEqual(r.netto_differenz_usdt, D(1))

    def test_duplikate_abgelehnt(self):
        with self.assertRaises(AbgleichFehler):
            abgleich([E("A", 1, D(1)), E("A", 1, D(2))], [])
        with self.assertRaises(AbgleichFehler):
            abgleich([], [E("A", 1, D(1)), E("A", 1, D(1))])

    def test_ungueltige_eingaben(self):
        for bad in (E("", 1, D(1)), E("A", 1.5, D(1)), E("A", -1, D(1)),
                    E("A", 1, 1.0), E("A", 1, D("NaN")), E("A", True, D(1))):
            with self.assertRaises(AbgleichFehler):
                abgleich([bad], [])

    def test_sperre_2027_wien(self):
        # 31.12.2026 23:59:59.999 Wien = 22:59:59.999 UTC: erlaubt
        abgleich([E("A", SPERRE_MS - 1, D(1))], [])
        self.assertEqual(SPERRE_MS, 1798758000000)  # 2026-12-31T23:00:00Z
        with self.assertRaises(AbgleichFehler):
            abgleich([E("A", SPERRE_MS, D(1))], [])

    def test_decimal_exakt(self):
        r = abgleich([E("A", 1, D("0.1"))], [E("A", 1, D("0.3"))])
        self.assertEqual(r.netto_differenz_usdt, D("0.2"))


if __name__ == "__main__":
    unittest.main()
