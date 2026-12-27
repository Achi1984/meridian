"""RE41: Reihenfolge der Extremwerte in fünf Schlusskursen (synthetisch, stdlib).

signals(prices) -> (tief_vor_hoch_und_spanne, nur_spanne, endpunktrendite)
Alle Schwellen sind strikt > 3 % und exakt mit Fraction gerechnet.
"""
from fractions import Fraction
from decimal import Decimal

N = 5
SCHWELLE = Fraction(3, 100)


def _exakt(x):
    if isinstance(x, bool) or not isinstance(x, (int, float, Fraction, Decimal)):
        raise TypeError("Preis muss int, float, Fraction oder Decimal sein")
    try:
        f = Fraction(x)
    except (ValueError, OverflowError) as e:  # nan, inf
        raise ValueError("Preis muss endlich sein") from e
    if f <= 0:
        raise ValueError("Preis muss positiv sein")
    return f


def signals(prices):
    p = [_exakt(x) for x in prices]
    if len(p) != N:
        raise ValueError("genau fünf Preise erforderlich")
    lo, hi = min(p), max(p)
    i_lo, i_hi = p.index(lo), p.index(hi)  # jeweils erstes Vorkommen
    spanne = hi / lo - 1 > SCHWELLE
    ende = p[-1] / p[0] - 1 > SCHWELLE
    return (spanne and i_lo < i_hi, spanne, ende)
