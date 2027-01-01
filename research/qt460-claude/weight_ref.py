"""Unabhängige Referenz für das Kelly-Gewicht (QT459, #3644). Nur Forschung."""
import math

MIN_N = 30


def _validate(returns):
    if not isinstance(returns, (list, tuple)):
        raise ValueError("returns muss eine Liste sein")
    out = []
    for r in returns:
        if isinstance(r, bool) or not isinstance(r, (int, float)):
            raise ValueError("ungültiger Wert")
        r = float(r)
        if not math.isfinite(r) or r <= -1.0:
            raise ValueError("Rendite muss endlich und > -1 sein")
        out.append(r)
    return out


def _slope(rs, f):
    """Ableitung von sum log(1+f*r); g ist konkav, die Ableitung fällt."""
    terms = []
    for r in rs:
        d = 1.0 + f * r
        if d <= 0.0:
            return -math.inf
        terms.append(r / d)
    return math.fsum(terms)


def weight(returns):
    rs = _validate(returns)
    n = len(rs)
    if n < MIN_N:
        return 0.0
    scale = max(abs(r) for r in rs)
    if scale == 0.0:
        return 0.0
    # Vorzeichen von sum(r) skaliert bestimmen (kein Überlauf)
    if math.fsum(r / scale for r in rs) <= 0.0:
        f = 0.0  # konkav, Maximum bei 0; bei Gleichstand kleinstes f
    elif _slope(rs, 1.0) >= 0.0:
        f = 1.0
    else:
        lo, hi = 0.0, 1.0
        for _ in range(200):
            mid = (lo + hi) / 2.0
            if _slope(rs, mid) > 0.0:
                lo = mid
            else:
                hi = mid
        f = lo
    return f / 4.0 * n / (n + MIN_N)
