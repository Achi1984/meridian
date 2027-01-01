"""Unabhängige Referenz der Risikokappe (QT659, #3783). Nur Forschung."""
import math


def _num(x, name):
    if isinstance(x, bool) or not isinstance(x, (int, float)) or not math.isfinite(x):
        raise ValueError(f"{name} ungültig: {x!r}")
    return float(x)


def cap(rho, used, count):
    """Budget je neuem Signal: min(0.5, (1/(1+max(0,rho)) - used)/count)."""
    rho = _num(rho, "rho")
    used = _num(used, "used")
    if not -1.0 <= rho <= 1.0:
        raise ValueError(f"rho außerhalb [-1,1]: {rho}")
    if not 0.0 <= used <= 0.5:
        raise ValueError(f"used außerhalb [0,0.5]: {used}")
    if isinstance(count, bool) or not isinstance(count, int) or count not in (1, 2):
        raise ValueError(f"count muss 1 oder 2 sein: {count!r}")
    return min(0.5, (1.0 / (1.0 + max(0.0, rho)) - used) / count)
