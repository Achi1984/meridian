"""Isolierte Referenz (QT314, #3569): Risikobudget mit empirisch logoptimalem Anteil.

Nur Standardbibliothek, keine Anbindung an Betrieb oder Paperbots.
"""
import math

MIN_OBS = 30
CAP = 0.01
START_CAPITAL = 1000.0
ITERATIONS = 200


def _check(values, name):
    out = []
    for v in values:
        x = float(v)
        if not math.isfinite(x) or x < -1:
            raise ValueError(f"{name}: Rendite muss endlich und >= -1 sein: {v!r}")
        out.append(x)
    return out


def _slope(sample, f):
    """Ableitung der mittleren Log-Wachstumsrate nach f."""
    total = 0.0
    for r in sample:
        denom = 1.0 + f * r
        if denom <= 0:
            return -math.inf
        total += r / denom
    return total / len(sample)


def optimal_fraction(sample):
    """Logoptimaler Anteil in [0,1] per Bisektion der (fallenden) Ableitung."""
    n = len(sample)
    if n < MIN_OBS or sum(sample) / n <= 0:
        return 0.0
    if _slope(sample, 1.0) >= 0:
        return 1.0
    lo, hi = 0.0, 1.0
    for _ in range(ITERATIONS):
        mid = (lo + hi) / 2
        if _slope(sample, mid) > 0:
            lo = mid
        else:
            hi = mid
    return (lo + hi) / 2


def weight(sample):
    n = len(sample)
    if n < MIN_OBS:
        return 0.0
    f = optimal_fraction(sample)
    return min(CAP, f / 4 * n / (n + MIN_OBS))


def evaluate(history, returns):
    """Endkapital (float); history wird nicht verändert."""
    seen = _check(history, "history")
    rets = _check(returns, "returns")
    capital = START_CAPITAL
    for r in rets:
        capital *= 1.0 + weight(seen) * r
        seen.append(r)
    return float(capital)
