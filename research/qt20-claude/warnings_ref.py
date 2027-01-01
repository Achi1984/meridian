"""Unabhängige Referenz für die Zählung gewarnter Intervalle (QT13–15, #3470).

Nur Standardbibliothek. Vergleiche laufen exakt (Fraction), ohne Rundung.
"""
from fractions import Fraction
from math import isfinite

SCHWELLE = Fraction(1, 20)  # 0.05


def counts(equity):
    """Zählt Intervalle und gewarnte Intervalle.

    equity: Liste positiver endlicher Tagesstände, erster Wert = Startkapital.
    Intervall i (i >= 1) reicht von equity[i-1] nach equity[i]. Es ist gewarnt,
    wenn am vorherigen Schluss 1 - equity[i-1] / max(equity[:i]) >= 0.05.
    Rückgabe: (alle, negativ, gewarnt, gewarnt_negativ, gewarnt_positiv).
    Ein Ertrag von genau 0 zählt weder als negativ noch als positiv.
    """
    werte = list(equity)
    for v in werte:
        if isinstance(v, bool) or not isinstance(v, (int, float, Fraction)):
            raise TypeError("Stände müssen Zahlen sein")
        if not isfinite(v) or v <= 0:
            raise ValueError("Stände müssen positiv und endlich sein")
    exakt = [Fraction(v) for v in werte]
    alle = neg = warn = warn_neg = warn_pos = 0
    peak = None
    for i in range(1, len(exakt)):
        prev, cur = exakt[i - 1], exakt[i]
        peak = prev if peak is None else max(peak, prev)
        alle += 1
        if cur < prev:
            neg += 1
        if 1 - prev / peak >= SCHWELLE:
            warn += 1
            if cur < prev:
                warn_neg += 1
            elif cur > prev:
                warn_pos += 1
    return (alle, neg, warn, warn_neg, warn_pos)
