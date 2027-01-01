import unittest
from decimal import Decimal as D

from cost_decomposition import decompose, vwap


class CostDecomposition(unittest.TestCase):
    def base(self, **kw):
        return decompose([(D("10"), D("100"))], [(D("11"), D("100"))], **kw)

    def test_vwap_mehrere_fills(self):
        self.assertEqual(vwap([(D("10"), D("1")), (D("12"), D("3"))]), D("11.5"))

    def test_netto_ohne_funding_und_bbo(self):
        r = self.base()
        self.assertEqual(r.gross, D("100"))
        self.assertEqual(r.fees, D("1000") * D("7") / 10000 + D("1100") * D("7") / 10000)
        self.assertEqual(r.fees, D("1.47"))
        self.assertEqual(r.net, D("98.53"))

    def test_funding_signiert(self):
        zahlt = self.base(funding=[(D("0.0001"), D("1000"))])
        erhaelt = self.base(funding=[(D("-0.0001"), D("1000"))])
        self.assertEqual(zahlt.funding, D("-0.1"))
        self.assertEqual(erhaelt.funding, D("0.1"))
        self.assertEqual(zahlt.net, D("98.43"))
        self.assertEqual(erhaelt.net, D("98.63"))

    def test_bbo_vorhanden(self):
        r = self.base(entry_bbo=(D("9.98"), D("10.00")), exit_bbo=(D("11.00"), D("11.04")))
        self.assertEqual(r.entry_slippage, D("1"))   # (10 - 9.99) * 100
        self.assertEqual(r.exit_slippage, D("2"))    # (11.02 - 11) * 100
        self.assertTrue(r.slippage_known)

    def test_bbo_fehlt_ist_unbekannt_nicht_null(self):
        r = self.base(entry_bbo=(D("9.98"), D("10.00")))
        self.assertIsNotNone(r.entry_slippage)
        self.assertIsNone(r.exit_slippage)
        self.assertFalse(r.slippage_known)
        self.assertEqual(r.net, D("98.53"))  # Netto unabhängig vom BBO

    def test_verlust(self):
        r = decompose([(D("10"), D("10"))], [(D("9"), D("10"))])
        self.assertEqual(r.gross, D("-10"))
        self.assertEqual(r.net, D("-10") - D("0.133"))

    def test_ungleiche_menge_und_ungueltige_eingaben(self):
        with self.assertRaises(ValueError):
            decompose([(D("10"), D("1"))], [(D("11"), D("2"))])
        with self.assertRaises(ValueError):
            vwap([])
        with self.assertRaises(ValueError):
            self.base(entry_bbo=(D("10"), D("9")))


if __name__ == "__main__":
    unittest.main()
