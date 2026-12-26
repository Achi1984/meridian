"""Unabhängige Referenzrechnung für die ALGO-Paper-Abnahme (M19.88, Refs #2646).

Reine Offline-Forschung, nur Standardbibliothek, keine Datenzugriffe.
"""
import math
import unittest

MINUTES = (210, 240, 270, 300, 330, 360, 390, 420)
FEE = 0.0007  # 7 bp je Seite


def _num(x):
    return isinstance(x, (int, float)) and not isinstance(x, bool) and math.isfinite(x)


def _pos(x):
    return _num(x) and x > 0


def independent(entry, closes, oi0, oi4):
    """Exit-Offsets in Minuten für 'Control', 'OI' und 'Adaptive'."""
    if not _pos(entry):
        raise ValueError("entry muss endlich und > 0 sein")
    for m in MINUTES:
        if m not in closes or not _num(closes[m]):
            raise ValueError(f"closes[{m}] fehlt oder ist nicht endlich")
    extend = (
        closes[240] > entry
        and closes[240] > closes[210]
        and _pos(oi0)
        and _pos(oi4)
        and oi4 > oi0
    )
    out = {"Control": 240, "OI": 480 if extend else 240}
    adaptive = 240
    if extend:
        adaptive = 480
        for k in (300, 360, 420):
            if closes[k] < entry or closes[k] <= closes[k - 30]:
                adaptive = k
                break
    out["Adaptive"] = adaptive
    return out


def pnl(usd, ask, bid, funding):
    """Netto-Return einer linearen Long-Position.

    Kauf zum ask, Verkauf zum bid, Stückzahl usd/ask. Kosten 7 bp je Seite
    vom jeweiligen Nominal. funding: Liste (mark, rate); positive rate wird
    vom Long gezahlt (Zahlung = Stück * mark * rate).
    """
    if not (_pos(usd) and _pos(ask) and _pos(bid)):
        raise ValueError("usd, ask und bid müssen endlich und > 0 sein")
    qty = usd / ask
    gross = qty * (bid - ask)
    fees = FEE * usd + FEE * qty * bid
    fund = 0.0
    for mark, rate in funding:
        if not (_num(mark) and _num(rate)):
            raise ValueError("funding enthält nicht endliche Werte")
        fund += qty * mark * rate
    return float((gross - fees - fund) / usd)


class Tests(unittest.TestCase):
    def closes(self, **kw):
        c = {m: 100.0 for m in MINUTES}
        c[210] = 99.0
        c[240] = 101.0
        for k, v in kw.items():
            c[int(k[1:])] = v
        return c

    def test_control_always_240(self):
        self.assertEqual(independent(100, self.closes(), 1, 2)["Control"], 240)

    def test_extend_all(self):
        r = independent(100, self.closes(c300=102, c360=103, c420=104), 1, 2)
        self.assertEqual(r, {"Control": 240, "OI": 480, "Adaptive": 480})

    def test_no_extend_conditions(self):
        base = dict(oi0=1, oi4=2)
        cases = [
            (100, self.closes(c240=100.0), 1, 2),  # nicht > entry
            (100, self.closes(c210=102.0), 1, 2),  # nicht > close 210
            (100, self.closes(), 2, 1),
            (100, self.closes(), 1, 1),
            (100, self.closes(), None, 2),
            (100, self.closes(), 1, None),
            (100, self.closes(), 0, 2),
            (100, self.closes(), float("nan"), 2),
            (100, self.closes(), 1, float("inf")),
        ]
        for e, c, a, b in cases:
            self.assertEqual(
                independent(e, c, a, b),
                {"Control": 240, "OI": 240, "Adaptive": 240},
            )
        self.assertEqual(independent(100, self.closes(), **base)["OI"], 480)

    def test_adaptive_first_trigger(self):
        c = self.closes(c300=102, c330=101, c360=99.0, c390=98, c420=97)
        self.assertEqual(independent(100, c, 1, 2)["Adaptive"], 360)
        # <= gegen k-30
        c = self.closes(c270=101.0, c300=101.0)
        self.assertEqual(independent(100, c, 1, 2)["Adaptive"], 300)
        c = self.closes(c300=102, c330=103, c360=104, c390=105, c420=104.5)
        self.assertEqual(independent(100, c, 1, 2)["Adaptive"], 420)

    def test_adaptive_ignores_non_check_minutes(self):
        c = self.closes(c300=102, c330=90, c360=103, c390=80, c420=104)
        self.assertEqual(independent(100, c, 1, 2)["Adaptive"], 480)

    def test_invalid_input(self):
        with self.assertRaises(ValueError):
            independent(0, self.closes(), 1, 2)
        with self.assertRaises(ValueError):
            independent(100, {240: 1}, 1, 2)

    def test_pnl_flat_costs_only(self):
        self.assertAlmostEqual(pnl(1000, 100, 100, []), -0.0014)

    def test_pnl_gain(self):
        # qty 10, gross 100, fees 0.7 + 0.0007*10*110=0.77
        self.assertAlmostEqual(pnl(1000, 100, 110, []), (100 - 0.7 - 0.77) / 1000)

    def test_pnl_funding(self):
        # qty 10; Zahlung 10*100*0.001 = 1 ; Erhalt bei negativer rate
        base = pnl(1000, 100, 100, [])
        self.assertAlmostEqual(pnl(1000, 100, 100, [(100, 0.001)]), base - 0.001)
        self.assertAlmostEqual(pnl(1000, 100, 100, [(100, -0.001)]), base + 0.001)

    def test_pnl_bad(self):
        with self.assertRaises(ValueError):
            pnl(1000, 0, 100, [])
        self.assertIsInstance(pnl(1000, 100, 90, []), float)


if __name__ == "__main__":
    unittest.main()
