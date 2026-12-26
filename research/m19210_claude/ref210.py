"""Unabhängige Referenz für ATR-Budget (M19.206). Nur synthetisch."""
import unittest


def budget(cap, weight, vol, used, risk, fee):
    """Kleinstes von Gewichts-/Restkapital-, Volatilitäts- und Risikobudget."""
    if not vol > 0:
        raise ValueError("vol muss positiv sein")
    notional = max(0, min(cap * weight, cap - used)) / (1 + fee)
    vol_cap = cap * weight * 0.01 / vol
    risk_cap = max(0, cap * 0.01 - risk) / vol
    return min(notional, vol_cap, risk_cap)


def atr(bars, period=14):
    """Wilder-ATR(14) / close je Bar; None, bis 14 TR vorliegen.

    bars: Tupel (open, high, low, close). Erster TR = high - low.
    """
    out = []
    prev_close = None
    value = None
    trs = []
    for _, high, low, close in bars:
        if prev_close is None:
            tr = high - low
        else:
            tr = max(high - low, abs(high - prev_close), abs(low - prev_close))
        prev_close = close
        if value is None:
            trs.append(tr)
            if len(trs) == period:
                value = sum(trs) / period
        else:
            value = (value * (period - 1) + tr) / period
        out.append(None if value is None else value / close)
    return out


class BudgetTest(unittest.TestCase):
    def test_notional_bindet(self):
        self.assertAlmostEqual(budget(1000, 0.5, 0.001, 0, 0, 0.0), 500)

    def test_fee(self):
        self.assertAlmostEqual(budget(1000, 0.5, 0.0001, 0, 0, 0.01), 500 / 1.01)

    def test_used_begrenzt(self):
        self.assertAlmostEqual(budget(1000, 0.5, 0.0001, 800, 0, 0.0), 200)

    def test_used_ueber_cap(self):
        self.assertEqual(budget(1000, 0.5, 0.01, 1200, 0, 0.0), 0)

    def test_vol_bindet(self):
        self.assertAlmostEqual(budget(1000, 0.5, 0.1, 0, 0, 0.0), 1000 * 0.5 * 0.01 / 0.1)

    def test_risiko_bindet(self):
        self.assertAlmostEqual(budget(1000, 0.5, 0.1, 0, 6, 0.0), 4 / 0.1)

    def test_risiko_aufgebraucht(self):
        self.assertEqual(budget(1000, 0.5, 0.1, 0, 10, 0.0), 0)
        self.assertEqual(budget(1000, 0.5, 0.1, 0, 20, 0.0), 0)

    def test_vol_nicht_positiv(self):
        with self.assertRaises(ValueError):
            budget(1000, 0.5, 0, 0, 0, 0.0)


class AtrTest(unittest.TestCase):
    def test_konstant(self):
        bars = [(10, 11, 9, 10)] * 20
        res = atr(bars)
        self.assertTrue(all(v is None for v in res[:13]))
        for v in res[13:]:
            self.assertAlmostEqual(v, 0.2)

    def test_erster_tr_ohne_vortag(self):
        bars = [(10, 12, 10, 11)] + [(11, 11, 11, 11)] * 13
        # TR: 2, dann 13x max(0,|11-11|,|11-11|)=0 -> ATR = 2/14, close 11
        self.assertAlmostEqual(atr(bars)[13], (2 / 14) / 11)

    def test_wilder_glaettung(self):
        bars = [(10, 11, 9, 10)] * 14 + [(10, 14, 10, 14)]
        # TR15 = max(4, 4, 0) = 4; ATR = (2*13 + 4)/14 = 30/14
        self.assertAlmostEqual(atr(bars)[14], (30 / 14) / 14)

    def test_luecke_nutzt_vorschlusskurs(self):
        bars = [(10, 11, 9, 10)] * 14 + [(20, 21, 20, 20)]
        # TR15 = max(1, 11, 10) = 11
        self.assertAlmostEqual(atr(bars)[14], ((2 * 13 + 11) / 14) / 20)

    def test_zu_kurz(self):
        self.assertEqual(atr([(1, 2, 1, 2)] * 5), [None] * 5)
        self.assertEqual(atr([]), [])


if __name__ == "__main__":
    unittest.main()
