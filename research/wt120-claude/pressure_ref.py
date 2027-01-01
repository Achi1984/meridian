"""Referenz für Druck und Open Interest (WT117, #3760). Nur Standardbibliothek."""
from fractions import Fraction
from numbers import Real
from math import isfinite


def _num(x):
    """Exakter Wert oder None bei None, bool, Nicht-Zahl, NaN und Unendlich."""
    if x is None or isinstance(x, bool) or not isinstance(x, Real):
        return None
    try:
        if not isfinite(x):
            return None
        return Fraction(x)
    except (TypeError, ValueError, OverflowError):
        return None


def _pressure(d, v, buy):
    """Signierter Druck d*(2*buy/v-1) exakt, None bei ungültigen Eingaben."""
    v, buy = _num(v), _num(buy)
    if v is None or buy is None or v <= 0 or buy < 0 or buy > v:
        return None
    return d * (2 * buy / v - 1)


def flags(d, v0, buy0, v1, buy1, oi0, oi1):
    """Gibt (oi_fell, faded) zurück.

    oi_fell: beide OI vorhanden und positiv, oi1 strikt kleiner als oi0.
    faded: Druck in 0 positiv und in 1 strikt kleiner als in 0.
    """
    a, b = _num(oi0), _num(oi1)
    oi_fell = a is not None and b is not None and a > 0 and b > 0 and b < a

    faded = False
    if not isinstance(d, bool) and d in (1, -1):
        p0 = _pressure(d, v0, buy0)
        p1 = _pressure(d, v1, buy1)
        faded = p0 is not None and p1 is not None and p0 > 0 and p1 < p0
    return oi_fell, faded
