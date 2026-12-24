"""M15.39. One short re-entry within the original 120-hour horizon."""
import numpy as np


def start_hour(bars, fill):
    """First executable open after a strict three-hour decline since exit."""
    if not isinstance(fill, (int, np.integer)) or not 0 <= fill <= 120:
        raise ValueError("Invalid exit hour")
    for h in range(fill + 3, 119):
        if bars[h, 0] < bars[h - 3, 0]:
            return h + 1
    return None


def short_leg(row, start, bp, slip):
    """Short 250 USDT from start until net stop or original expiry.

    Cumulative funding is per unit of original notional. Translate to the
    new entry and count only settlements strictly after the new fill.
    """
    order, bars, f, _, _ = row
    if not isinstance(start, (int, np.integer)) or not 1 <= start < 120:
        raise ValueError("Re-entry must precede expiry")
    if len(bars) != 120 or len(f) != 121:
        raise ValueError("Incomplete price or funding history")
    a = bars[start:]
    entry = a[0, 0]
    fee = bp / 10000.
    credit = (f[start:] - f[start]) * order.entry / entry
    stops = entry * np.clip((1.10 - fee + credit[:-1]) / (1 + fee), 0, 1.10)
    hits = np.flatnonzero(a[:, 1] >= stops)
    if hits.size:
        t = int(hits[0])
        px = max(a[t, 0], stops[t]) * (1 + slip / 10000.)
        reason = "stop"
    else:
        t = len(a)
        px = order.exit
        reason = "expiry"
    # Same stop-bar opening mark and subsequent fill convention as M15.20.
    marks = np.r_[a[:t + 1, 0], px] / entry
    curve = 250 * (1 - marks + credit[np.minimum(np.arange(len(marks)), t)] - fee)
    curve[-1] -= 250 * fee * marks[-1]
    result = dict(hour=t, price=250 * (1 - px / entry), credit=250 * credit[t],
                  fees=250 * fee * (1 + px / entry), net=curve[-1])
    return curve, result, reason
