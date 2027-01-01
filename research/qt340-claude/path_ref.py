"""Unabhängige Referenz: Pfadwiedergabe mit empirisch logoptimalem Anteil (nur Forschung)."""
import math

START_CAPITAL = 1000.0
MIN_OBS = 30
MAX_WEIGHT = 0.01


def _check(values, name):
    out = []
    for v in values:
        v = float(v)
        if not math.isfinite(v) or v < -1:
            raise ValueError(f"{name}: endliche Renditen >= -1 erforderlich")
        out.append(v)
    return out


def _optimal_fraction(history):
    """Anteil f in [0,1], der mean(log(1+f*r)) maximiert (Bisektion der Ableitung)."""
    n = len(history)
    if n < MIN_OBS or sum(history) / n <= 0:
        return 0.0
    has_wipeout = any(r == -1 for r in history)

    def deriv(f):
        return sum(r / (1 + f * r) for r in history) / n

    if not has_wipeout and deriv(1.0) >= 0:
        return 1.0
    lo, hi = 0.0, 1.0
    for _ in range(100):
        mid = (lo + hi) / 2
        if mid >= 1.0:
            break
        if deriv(mid) > 0:
            lo = mid
        else:
            hi = mid
    return lo


def replay(history, returns):
    hist = _check(history, "history")
    rets = _check(returns, "returns")
    capital = START_CAPITAL
    result = []
    for r in rets:
        n = len(hist)
        f = _optimal_fraction(hist)
        weight = min(MAX_WEIGHT, f / 4 * n / (n + MIN_OBS)) if f > 0 else 0.0
        capital *= 1 + weight * r
        result.append((weight, capital))
        hist.append(r)
    return result
