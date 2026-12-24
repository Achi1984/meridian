"""Liquiditätsfilter ohne Zukunftsdaten (M15.22, Refs #2477)."""
import math
import statistics
from datetime import date

MIN_PAIRS = 5


def _ok(x):
    return (isinstance(x, (int, float)) and not isinstance(x, bool)
            and math.isfinite(x) and x > 0)


def _day(d):
    try:
        return date.fromisoformat(d)
    except (TypeError, ValueError):
        return None


def liquid(history, day, volume, depth):
    """True, wenn volume und depth gültig sind und je >= Median der
    gültigen Paare strikt früherer Tage liegen (mindestens fünf Paare)."""
    today = _day(day)
    if today is None or not (_ok(volume) and _ok(depth)):
        return False
    vols, deps = [], []
    for row in history:
        d, v, p = row
        dd = _day(d)
        if dd is None or dd >= today or not (_ok(v) and _ok(p)):
            continue
        vols.append(v)
        deps.append(p)
    if len(vols) < MIN_PAIRS:
        return False
    return volume >= statistics.median(vols) and depth >= statistics.median(deps)
