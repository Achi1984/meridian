"""WT51–55. Fractions of the original position, indexed by UTC candle."""
from pathlib import Path
import sys

sys.path.append(str(Path(__file__).resolve().parents[1] / "wt36"))
sys.path.append(str(Path(__file__).resolve().parents[1]))
from wt36 import fill


def exit_parts(bars, j, end, d, low, high, adaptive=False):
    """Enter on open j. Return fills before end (exclusive), including the final mark.

    The outstanding bracket handles open gaps before any queued order. A queued
    half-sale activates the new stop only after that sale. No close-trigger can
    affect that same candle's fills. Fractions always refer to original size.
    """
    if d not in (-1, 1) or not 0 <= j < end <= len(bars) or low > high:
        raise ValueError("invalid direction, interval or bounds")
    entry = bars[j][0]
    target = entry * (1 + d * .025)
    trigger = entry * (1 + d * .015)
    stop = entry * (1 - d * .015)
    parts = []
    remaining = 1.
    pending = None
    for i in range(j, end):
        bar = bars[i][:5]
        if not adaptive:
            hit = fill(bar, entry, d, i == end - 1)
            if hit:
                return [(i, remaining, *hit)]
            continue

        o, h, l, c, _ = bar
        adverse, favorable = (l, h) if d == 1 else (h, l)
        if d * (o - stop) <= 0:
            return parts + [(i, remaining, o, 'gap' if not parts else 'be_gap')]
        if d * (o - target) >= 0:
            return parts + [(i, remaining, target, 'tp')]
        if pending == 'invalid':
            return parts + [(i, remaining, o, 'invalid')]
        if pending == 'half':
            parts.append((i, .5, o, 'half'))
            remaining = .5
            stop = entry
            if d * (o - stop) <= 0:
                return parts + [(i, remaining, o, 'be_gap')]
        pending = None
        if d * (adverse - stop) <= 0:
            return parts + [(i, remaining, stop, 'be' if parts else 'sl')]
        if d * (favorable - target) >= 0:
            return parts + [(i, remaining, target, 'tp')]
        if i == end - 1:
            return parts + [(i, remaining, c, 'end')]
        if (d == -1 and c > high) or (d == 1 and c < low):
            pending = 'invalid'
        elif not parts and d * (c - trigger) >= 0:
            pending = 'half'
    raise AssertionError("unclosed trade")
