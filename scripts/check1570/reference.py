"""Referenzimplementierung des dynamischen Ausstiegssignals (M15.67)."""
import math


def _pos(x):
    if isinstance(x, bool) or not isinstance(x, (int, float)):
        return False
    return math.isfinite(x) and x > 0


def signal(p0, p3, p6, oi3, oi6, volumes):
    """True, wenn alle Eingaben gültig sind und alle Bedingungen gelten."""
    try:
        if not all(_pos(x) for x in (p0, p3, p6, oi3, oi6)):
            return False
        if volumes is None or isinstance(volumes, (str, bytes)):
            return False
        vols = list(volumes)
        if len(vols) != 6 or not all(_pos(v) for v in vols):
            return False
    except TypeError:
        return False
    r6 = p6 / p3
    r3 = p3 / p0
    return (
        r6 >= 1.05
        and r6 > r3
        and oi6 < oi3
        and sum(vols[3:]) > sum(vols[:3])
    )
