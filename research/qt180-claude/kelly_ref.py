"""Unabhängige Referenz für Kelly-Größe (QT171–175, #3519). Nur Forschung, Standardbibliothek."""
import math

MIN_OBS = 30
FRACTION = 0.25
SHRINK = 30
START = 1000.0
CAP = 1000.0


def _check(returns):
    out = []
    for r in returns:
        r = float(r)
        if not math.isfinite(r) or r <= -1:
            raise ValueError("Rendite muss endlich und > -1 sein")
        out.append(r)
    return out


def size(returns):
    rs = _check(returns)
    n = len(rs)
    if n < MIN_OBS or sum(rs) / n <= 0:
        return 0.0
    # d/df sum log(1+f r) = sum r/(1+f r) ist fallend (konkav), Nullstelle per Bisektion.
    def g(f):
        return sum(r / (1 + f * r) for r in rs)

    if g(1.0) >= 0:
        f = 1.0
    else:
        lo, hi = 0.0, 1.0
        for _ in range(200):
            mid = (lo + hi) / 2
            if g(mid) > 0:
                lo = mid
            else:
                hi = mid
        f = (lo + hi) / 2
    return f * FRACTION * n / (n + SHRINK)


def wealth(returns, weights):
    if len(returns) != len(weights):
        raise ValueError("returns und weights brauchen gleiche Länge")
    capital = START
    for r, w in zip(returns, weights):
        capital += min(CAP, capital) * float(w) * float(r)
    return float(capital)
