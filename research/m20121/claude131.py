"""M20.131 unabhängige Ausstiegsreferenz (nur stdlib, nullbasierte Indizes)."""
import math
from decimal import Decimal

ACTIVATE = Decimal("0.01")
NET_MAX = Decimal("0.005")


def _usable(x):
    if x is None or isinstance(x, bool):
        return False
    if isinstance(x, Decimal):
        return x.is_finite()
    return math.isfinite(x)


def exit_index(rows):
    """rows: nichtleere Folge (net, excess, acceleration, volume_ratio)."""
    rows = list(rows)
    if not rows:
        raise ValueError("rows darf nicht leer sein")
    last = len(rows) - 1
    active = None
    for i, (net, excess, accel, vol) in enumerate(rows):
        if active is None:
            if net >= ACTIVATE:
                active = i
            continue
        if not (_usable(excess) and _usable(accel) and _usable(vol)):
            continue
        if net <= NET_MAX and excess <= 0 and (accel < 0 or vol < 1):
            return min(i + 1, last)
    return last
