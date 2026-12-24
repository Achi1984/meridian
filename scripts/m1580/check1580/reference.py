"""Unabhängige Referenzfunktionen für den Vorabplan #2510 (nur Standardbibliothek)."""
import math
import statistics

START_HOUR = 120
LOOKBACK_DAYS = 10


def _valid(x):
    return (
        isinstance(x, (int, float))
        and not isinstance(x, bool)
        and math.isfinite(x)
        and x > 0
    )


def vol(opens):
    """Stichproben-Standardabweichung der log. Renditen der letzten 14 Opens."""
    last = list(opens)[-14:]
    if len(last) - 1 < 4 or not all(_valid(x) for x in last):
        return None
    rets = [math.log(b / a) for a, b in zip(last, last[1:])]
    result = statistics.stdev(rets)
    if not math.isfinite(result) or result == 0:
        return None
    return result


def weight(value, prior, kind):
    """Gewicht aus value relativ zum Median früherer Werte, begrenzt auf 0.5..1.5."""
    if kind not in ("vol", "depth"):
        raise ValueError(f"unbekannte Art: {kind!r}")
    clean = [p for p in prior if _valid(p)]
    if len(clean) < 5 or not _valid(value):
        return 1.0
    med = statistics.median(clean)
    raw = med / value if kind == "vol" else math.sqrt(value / med)
    return min(1.5, max(0.5, raw))


def extend_long(entry, bars, day_opens, max_hour):
    """Verlängerter Long-Ausstieg: (Stunde, Preis, Grund)."""
    for h in range(START_HOUR, max_hour):
        if h > START_HOUR and h % 24 == 0:
            idx = LOOKBACK_DAYS + (h - START_HOUR) // 24
            if day_opens[idx] < min(day_opens[idx - LOOKBACK_DAYS:idx]):
                return (h, day_opens[idx], "channel")
        o, _hi, lo, _c = bars[h - START_HOUR]
        if lo <= entry:
            return (h, min(o, entry), "breakeven")
    return (max_hour, day_opens[-1], "expiry")
