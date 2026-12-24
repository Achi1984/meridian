"""Relativer Umsatz vor D7: D5 muss mindestens dem Median von D1..D4 entsprechen."""
import math
import statistics
from numbers import Real


def _valid(v):
    if isinstance(v, bool) or not isinstance(v, Real):
        return False
    try:
        return math.isfinite(v) and v > 0
    except (TypeError, ValueError, OverflowError):
        return False


def passes(volumes):
    """volumes: fünf Tagesumsätze D1..D5 chronologisch. Ungültig -> False."""
    try:
        values = list(volumes)
    except TypeError:
        return False
    if len(values) != 5 or not all(_valid(v) for v in values):
        return False
    return values[4] >= statistics.median(values[:4])
