"""Isolated simple 14-period ATR reference."""

from math import isfinite
from statistics import mean


def atr(rows):
    rows = tuple(rows)
    if len(rows) != 14:
        raise ValueError("ATR requires exactly 14 rows")

    ranges = []
    for high, low, previous_close in rows:
        if not all(isfinite(value) and value > 0
                   for value in (high, low, previous_close)):
            raise ValueError("prices must be positive and finite")
        ranges.append(max(high - low, abs(high - previous_close),
                          abs(low - previous_close)))
    return float(mean(ranges))
