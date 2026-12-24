"""Referenz: Open-Interest-Anstieg vor Tagesbeginn (UTC)."""
import math
from datetime import datetime, timedelta

_FMT = "%Y-%m-%d %H:%M:%S"


def _value(history, key):
    v = history.get(key)
    if isinstance(v, bool) or not isinstance(v, (int, float)):
        return None
    v = float(v)
    if not math.isfinite(v) or v <= 0:
        return None
    return v


def rising(history, day, hours):
    """True, wenn OI 15 Minuten vor Tagesbeginn (UTC) strikt größer ist als
    genau `hours` Stunden früher. None bei fehlenden/ungültigen Werten."""
    try:
        start = datetime.strptime(day, "%Y-%m-%d")
        now = (start - timedelta(minutes=15)).strftime(_FMT)
        before = (start - timedelta(minutes=15, hours=hours)).strftime(_FMT)
    except (TypeError, ValueError, OverflowError):
        return None
    if not isinstance(history, dict):
        return None
    a = _value(history, now)
    b = _value(history, before)
    if a is None or b is None:
        return None
    return a > b
