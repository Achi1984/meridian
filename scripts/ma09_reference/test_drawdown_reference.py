import os
import sys
import unittest
from decimal import Decimal

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from drawdown_reference import Gesperrt, evaluate, evaluate_or_block  # noqa: E402


def rows(values, account="A", start=0):
    return [{"account": account, "ts": f"2026-01-01T{start + i:02d}:00:00Z",
             "equity_before_funding": str(v)} for i, v in enumerate(values)]


def fund(fid, hour, amount, account="A"):
    return {"id": fid, "account": account, "ts": f"2026-01-01T{hour:02d}:00:00Z",
            "amount": str(amount)}


class Rechnung(unittest.TestCase):
    def test_ohne_funding(self):
        # 100,120,90,110: Hoch 01:00, Tief 02:00, (120-90)/120 = 25 %
        r = evaluate("A", rows([100, 120, 90, 110]), [])
        self.assertEqual(Decimal(r["max_drawdown_pct_before"]), Decimal(25))
        self.assertEqual(r["peak_ts_before"], "2026-01-01T01:00:00Z")
        self.assertEqual(r["trough_ts_before"], "2026-01-01T02:00:00Z")
        self.assertEqual(r["max_drawdown_pct_after"], r["max_drawdown_pct_before"])
        self.assertEqual(Decimal(r["funding_total"]), 0)

    def test_negatives_funding_vertieft(self):
        # Funding -10 bei 02:00 (kumuliert): nachher 100,120,80,100 -> 40/120
        r = evaluate("A", rows([100, 120, 90, 110]), [fund("f1", 2, -10)])
        self.assertEqual([x["equity"] for x in r["equity_after_funding"]],
                         ["100", "120", "80", "100"])
        self.assertEqual(Decimal(r["max_drawdown_pct_after"]),
                         Decimal(40) / Decimal(120) * 100)
        self.assertEqual(r["trough_ts_after"], "2026-01-01T02:00:00Z")
        self.assertEqual(Decimal(r["funding_total"]), -10)

    def test_positives_funding_mildert(self):
        # +30 bei 02:00: nachher 100,120,120,140 -> kein Rückgang
        r = evaluate("A", rows([100, 120, 90, 110]), [fund("f1", 2, 30)])
        self.assertEqual(Decimal(r["max_drawdown_pct_after"]), 0)
        self.assertEqual(r["peak_ts_after"], r["trough_ts_after"])
        self.assertEqual(Decimal(r["max_drawdown_pct_before"]), 25)

    def test_abweichende_hoechststaende(self):
        # vorher Hoch 01:00 (120), nachher durch +50 bei 03:00 neues Hoch 03:00
        # vorher: 100,120,90,80 -> 40/120 = 33,33 %, Hoch 01, Tief 03
        # nachher: 100,120,90,130 (+50) -> max Rückgang bleibt 25 %, Hoch 01, Tief 02
        r = evaluate("A", rows([100, 120, 90, 80]), [fund("f1", 3, 50)])
        self.assertEqual(r["peak_ts_before"], "2026-01-01T01:00:00Z")
        self.assertEqual(r["trough_ts_before"], "2026-01-01T03:00:00Z")
        self.assertEqual(Decimal(r["max_drawdown_pct_after"]), 25)
        self.assertEqual(r["peak_ts_after"], "2026-01-01T01:00:00Z")
        self.assertEqual(r["trough_ts_after"], "2026-01-01T02:00:00Z")

    def test_gleichzeitige_zahlungen_summiert(self):
        # +5, -20, +5 bei 01:00 = -10; nachher 100,90,80
        ev = [fund("a", 1, 5), fund("b", 1, -20), fund("c", 1, 5)]
        r = evaluate("A", rows([100, 100, 90]), ev)
        self.assertEqual([x["equity"] for x in r["equity_after_funding"]],
                         ["100", "90", "80"])
        self.assertEqual(Decimal(r["max_drawdown_pct_after"]), 20)
        # Reihenfolge der Buchungen ändert nichts
        r2 = evaluate("A", rows([100, 100, 90]), list(reversed(ev)))
        self.assertEqual(r, r2)

    def test_gleiche_id_in_anderem_konto_ist_nur_im_eigenen_konto_eindeutig(self):
        ev = [fund("x", 1, 1)]
        self.assertEqual(evaluate("A", rows([100, 100]), ev)["status"], "ok")

    def test_gleichstand_hoch_nimmt_frueheres(self):
        r = evaluate("A", rows([100, 100, 50]), [])
        self.assertEqual(r["peak_ts_before"], "2026-01-01T00:00:00Z")
        self.assertEqual(Decimal(r["max_drawdown_pct_before"]), 50)


class Sperren(unittest.TestCase):
    def blocked(self, r, f, account="A"):
        with self.assertRaises(Gesperrt):
            evaluate(account, r, f)
        res = evaluate_or_block(account, r, f)
        self.assertEqual(res["status"], "gesperrt")

    def test_luecke(self):
        r = rows([100, 100, 100])
        del r[1]
        self.blocked(r, [])

    def test_doppelte_zeile(self):
        r = rows([100, 100])
        self.blocked(r + [r[0]], [])

    def test_doppelbuchung(self):
        self.blocked(rows([100, 100]), [fund("d", 1, 1), fund("d", 0, 2)])

    def test_falsches_konto_funding(self):
        self.blocked(rows([100, 100]), [fund("a", 1, 1, account="B")])

    def test_falsches_konto_zeile(self):
        self.blocked(rows([100, 100], account="B"), [])

    def test_fehlende_historie(self):
        self.blocked([], [])
        self.blocked(rows([100]), [])

    def test_funding_ausserhalb_historie(self):
        self.blocked(rows([100, 100]), [fund("a", 5, 1)])

    def test_ungueltige_eingaben(self):
        self.blocked(rows([100, 0]), [])
        self.blocked(rows([100, 100]), [fund("", 1, 1)])
        self.blocked(rows([100, 100]), [fund("a", 1, "abc")])
        self.blocked(rows([100, 100]), [fund("a", 1, "NaN")])
        r = rows([100, 100])
        r[1]["ts"] = "2026-01-01T01:30:00Z"
        self.blocked(r, [])
        r[1]["ts"] = "2026-01-01T01:00:00+02:00"
        self.blocked(r, [])
        r[1]["ts"] = "2026-01-01T01:00:00"
        self.blocked(r, [])

    def test_eigenkapital_nach_funding_nicht_positiv(self):
        self.blocked(rows([100, 100]), [fund("a", 1, -100)])

    def test_kein_konto(self):
        self.blocked(rows([100, 100]), [], account="")


if __name__ == "__main__":
    unittest.main()
