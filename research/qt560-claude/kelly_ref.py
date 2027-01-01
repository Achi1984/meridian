"""Unabhängige Referenz: gedeckelte Kelly-Gewichtung für Paketrenditen."""
import math

MIN_N = 30


def _check(xs):
    if not isinstance(xs, (list, tuple)):
        raise ValueError("xs muss eine Liste sein")
    for x in xs:
        if isinstance(x, bool) or not isinstance(x, (int, float)):
            raise ValueError("Rendite muss eine Zahl sein")
        if not math.isfinite(x) or x <= -1:
            raise ValueError("Rendite muss endlich und > -1 sein")


def _best_f(xs):
    """Maximiert sum log(1+f*x) auf [0,1]; bei Gleichstand das kleinste f."""
    # Konkav: Ableitung g'(f) = sum x/(1+f x) ist monoton fallend.
    def d(f):
        return math.fsum(x / (1.0 + f * x) for x in xs)

    if d(0.0) <= 0:
        return 0.0
    if d(1.0) >= 0:
        return 1.0
    lo, hi = 0.0, 1.0
    for _ in range(200):
        mid = (lo + hi) / 2
        if mid == lo or mid == hi:
            break
        if d(mid) > 0:
            lo = mid
        else:
            hi = mid
    return lo if d(lo) <= 0 else hi if d(hi) <= 0 else (lo + hi) / 2


def weight(xs):
    _check(xs)
    n = len(xs)
    if n < MIN_N:
        return 0.0
    f = _best_f(list(xs))
    return f / 4 * n / (n + MIN_N)
