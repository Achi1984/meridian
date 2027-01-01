"""Unabhängige Portfolio-Kelly-Referenz (nur Forschung, Standardbibliothek).

weights(a, b) maximiert S(x, y) = sum(log(1 + x*a_i + y*b_i))
unter x >= 0, y >= 0, x + y <= 1 und gibt (x, y) vor jeder Viertelung zurück.

Verfahren: verschachtelte eindimensionale Suche. S ist konkav. Innen wird für
festes x die Nullstelle der (monoton fallenden) Ableitung nach y durch
Bisektion gesucht, außen die konkave Wertfunktion g(x) = max_y S(x, y) per
Dreiteilung über [0, 1] maximiert.
"""
import math

_INNER_ITERS = 100
_OUTER_ITERS = 120


def _check(a, b):
    a, b = list(a), list(b)
    if not a or len(a) != len(b):
        raise ValueError("a und b müssen gleich lang und nicht leer sein")
    for v in a + b:
        if isinstance(v, bool) or not math.isfinite(v) or v <= -1:
            raise ValueError("Renditen müssen endlich und > -1 sein")
    return [float(v) for v in a], [float(v) for v in b]


def _logsum(x, y, a, b):
    return sum(math.log1p(x * u + y * v) for u, v in zip(a, b))


def _best_y(x, a, b):
    """Bestes y in [0, 1-x] bei festem x."""
    hi = 1.0 - x
    if hi <= 0.0:
        return 0.0
    base = [x * u for u in a]

    def dy(y):
        return sum(v / (1.0 + s + y * v) for s, v in zip(base, b))

    if dy(0.0) <= 0.0:
        return 0.0
    if dy(hi) >= 0.0:
        return hi
    lo = 0.0
    for _ in range(_INNER_ITERS):
        mid = (lo + hi) / 2.0
        if dy(mid) > 0.0:
            lo = mid
        else:
            hi = mid
    return (lo + hi) / 2.0


def weights(a, b):
    a, b = _check(a, b)

    def g(x):
        return _logsum(x, _best_y(x, a, b), a, b)

    lo, hi = 0.0, 1.0
    for _ in range(_OUTER_ITERS):
        m1 = lo + (hi - lo) / 3.0
        m2 = hi - (hi - lo) / 3.0
        if g(m1) < g(m2):
            lo = m1
        else:
            hi = m2
    x = (lo + hi) / 2.0
    y = _best_y(x, a, b)
    # Randkandidaten gegen Rundung absichern
    best = (_logsum(x, y, a, b), x, y)
    for cx in (0.0, 1.0):
        cy = _best_y(cx, a, b)
        cand = (_logsum(cx, cy, a, b), cx, cy)
        if cand[0] > best[0]:
            best = cand
    return best[1], best[2]
