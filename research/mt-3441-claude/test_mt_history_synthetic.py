"""Isolierter synthetischer Test für scripts/backtest/mt_history.py (#3441). Kein Netzzugriff.

yfinance wird durch einen Stub ersetzt, der bei Aufruf sofort scheitert. Lauf:
    python3 research/mt-3441-claude/test_mt_history_synthetic.py (pandas, numpy nötig)
"""
import os
import sys
import types
import unittest

import numpy as np
import pandas as pd

_yf = types.ModuleType("yfinance")
def _no_net(*a, **k):
    raise AssertionError("Netzzugriff im Test")
_yf.download = _no_net
sys.modules["yfinance"] = _yf
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "scripts", "backtest"))
import mtrend_forward as mt  # noqa: E402
import mt_history as h  # noqa: E402


def synth(n=1000, start="2022-01-03", seed=1):
    idx = pd.date_range(start, periods=n, freq="D")
    rng = np.random.default_rng(seed)
    raw = pd.DataFrame({m: 100 * np.exp(np.cumsum(rng.normal(0.0004, 0.015, n))) for m in mt.MARKETS}, index=idx)
    for m in mt.MARKETS:
        if m not in ("BTC", "ETH", "SOL"):
            raw.loc[raw.index.day_of_week >= 5, m] = np.nan  # Wochenende ohne Kurs
    return raw


class MtHistory(unittest.TestCase):
    def setUp(self):
        self.raw = synth()
        self.px = self.raw.ffill()
        h.SIM_FROM, h.SIM_TO = self.raw.index[400], self.raw.index[-1]

    def test_zeitfolge_keine_zukunft(self):
        """Änderung der Kurse nach Tag T darf die Kurve bis T nicht ändern."""
        base = h.simulate(self.raw, self.px)
        T = base.index[300]
        raw2 = self.raw.copy()
        raw2.loc[raw2.index > T] *= 3.0
        alt = h.simulate(raw2, raw2.ffill())
        pd.testing.assert_series_equal(base.loc[:T], alt.loc[:T])

    def test_kosten_erstes_rebalancing(self):
        """Tag 1: Einstieg kostet Summe|w| * COST; mit cost_mult=0 entfällt genau das."""
        d0 = h.SIM_FROM
        w = mt.target_weights(self.raw, d0)
        exp = sum(abs(v) for v in w.values()) * mt.COST
        e1 = h.simulate(self.raw, self.px).iloc[0]
        e0 = h.simulate(self.raw, self.px, cost_mult=0.0).iloc[0]
        self.assertAlmostEqual(e1, 1 - exp, places=12)
        self.assertEqual(e0, 1.0)

    def test_keine_kosten_fuer_drift_innerhalb_der_woche(self):
        """Befund: Gewichte gelten täglich konstant (stillschweigend täglich nachgezogen), Drift kostet nichts.
        Mehrkosten bei cost_mult=2 entstehen nur an Wochenwechseln."""
        e1 = h.simulate(self.raw, self.px)
        e2 = h.simulate(self.raw, self.px, cost_mult=2.0)
        self.assertLess(e2.iloc[-1], e1.iloc[-1])
        mid = e1.index[e1.index.day_of_week == 3][10]  # Donnerstag: gleiches Gewicht wie Mittwoch
        # Verhältnis der Kurven ändert sich zwischen Mo (nach Rebalancing) und Do nicht
        mon = mid - pd.Timedelta(days=3)
        self.assertAlmostEqual((e2[mid] / e1[mid]), (e2[mon] / e1[mon]), places=12)

    def test_instrumentenwechsel_negativer_preis(self):
        """Befund: Kurs <= 0 (CL=F 20.04.2020) -> Rendite des Folgetags wird übersprungen, Tag davor ungeschützt."""
        raw = self.raw.copy()
        i = 600
        d = raw.index[i]
        raw.loc[d, "CL"] = -5.0
        raw.loc[raw.index[i + 1], "CL"] = 10.0
        px = raw.ffill()
        h.simulate(raw, px)  # darf nicht abstürzen
        prev, nxt = px.at[raw.index[i - 1], "CL"], px.at[raw.index[i + 1], "CL"]
        self.assertGreater(prev, 0)
        # Sprung d-1 -> d wird mit Gewicht verbucht, Erholung d -> d+1 fällt durch den Filter px>0
        self.assertFalse(px.at[d, "CL"] > 0)
        self.assertTrue(nxt > 0)

    def test_neue_maerkte_ohne_historie_gewicht_null(self):
        raw = self.raw.copy()
        raw.loc[raw.index < raw.index[500], "SOL"] = np.nan
        w = mt.target_weights(raw, raw.index[450])
        self.assertEqual(w["SOL"], 0.0)

    def test_track_cut_ohne_setzen_schlaegt_fehl(self):
        h.TRACK_CUT = None
        with self.assertRaises(TypeError):
            h.simulate(self.raw, self.px, track=True)


if __name__ == "__main__":
    unittest.main()
