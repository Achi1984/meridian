"""Unabhängige Wochen-Kelly-Gegenrechnung (QT96, #3493). Nur Standardbibliothek."""
import math

MIN_WERTE = 30
KELLY_ANTEIL = 0.25
ITERATIONEN = 200


def _pruefe(returns):
    for r in returns:
        if isinstance(r, bool) or not isinstance(r, (int, float)):
            raise ValueError("Rendite muss eine Zahl sein")
        if not math.isfinite(r) or r <= -1:
            raise ValueError("Rendite muss endlich und > -1 sein")


def _ableitung(f, werte):
    return sum(r / (1.0 + f * r) for r in werte)


def _kelly(werte):
    """argmax_{f in [0,1]} sum log(1+f*r); konkav, daher Bisektion auf der Ableitung."""
    if all(r == 0 for r in werte):
        return 0.0
    if _ableitung(0.0, werte) <= 0:
        return 0.0
    if _ableitung(1.0, werte) >= 0:
        return 1.0
    lo, hi = 0.0, 1.0
    for _ in range(ITERATIONEN):
        mid = (lo + hi) / 2.0
        if _ableitung(mid, werte) > 0:
            lo = mid
        else:
            hi = mid
    return (lo + hi) / 2.0


def factors(returns):
    """Faktor je Index i aus returns[:max(0, i-1)]; None bei weniger als 30 Werten."""
    returns = list(returns)
    _pruefe(returns)
    out = []
    for i in range(len(returns)):
        werte = returns[:max(0, i - 1)]
        if len(werte) < MIN_WERTE:
            out.append(None)
        else:
            out.append(KELLY_ANTEIL * _kelly(werte))
    return out
