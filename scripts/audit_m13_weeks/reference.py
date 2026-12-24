"""Unabhängige Offline-Referenz für die M13-Wochenrechnung (nur Standardbibliothek)."""
import math
from datetime import date, timedelta
from fractions import Fraction

START_MONDAY = date(2021, 11, 29)
WEEKS = 262
FIRST_DAY = date(2021, 12, 1)
LAST_DAY = date(2026, 11, 25)


def _parse_day(s):
    if not isinstance(s, str) or len(s) != 10 or s[4] != "-" or s[7] != "-":
        raise ValueError(f"ungültiger Tag: {s!r}")
    if not (s[:4] + s[5:7] + s[8:]).isdigit() or not s.isascii():
        raise ValueError(f"ungültiger Tag: {s!r}")
    try:
        return date(int(s[:4]), int(s[5:7]), int(s[8:]))
    except ValueError:
        raise ValueError(f"ungültiger Tag: {s!r}") from None


def _parse_net(v):
    if isinstance(v, bool) or not isinstance(v, (int, float)):
        raise ValueError(f"ungültiger Wert: {v!r}")
    if not math.isfinite(v):
        raise ValueError(f"nicht endlich: {v!r}")
    return Fraction(v)


def verify(rows):
    """Liefert dict mit net, ex5, share, t. Tage außerhalb des Fensters zählen nicht."""
    if not isinstance(rows, (list, tuple)):
        raise ValueError("rows muss eine Liste sein")
    weeks = [Fraction(0)] * WEEKS
    for r in rows:
        if not isinstance(r, dict) or "day" not in r or "net" not in r:
            raise ValueError(f"ungültige Zeile: {r!r}")
        d = _parse_day(r["day"])
        n = _parse_net(r["net"])
        if FIRST_DAY <= d <= LAST_DAY:
            weeks[(d - START_MONDAY).days // 7] += n
    total = sum(weeks, Fraction(0))
    top5 = sum(sorted((w for w in weeks if w > 0), reverse=True)[:5], Fraction(0))
    pos = sum((w for w in weeks if w > 0), Fraction(0))
    mean = total / WEEKS
    ss = sum(((w - mean) ** 2 for w in weeks), Fraction(0))
    if ss == 0:
        t = None
    else:
        sd = math.sqrt(float(ss / (WEEKS - 1)))
        t = float(mean) / sd * math.sqrt(WEEKS)
    return {
        "net": float(total),
        "ex5": float(total - top5),
        "share": None if pos == 0 else float(top5 / pos),
        "t": t,
    }
