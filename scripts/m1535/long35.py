"""M15.34. Isolated long following an archive signal."""
import numpy as np


def long_leg(row, start, bp, slip):
    """Fixed 250 USDT, 12 hourly bars. Caller supplies relative fill hour.

    The cumulative book funding series is quoted per original short notional.
    Rebase to long entry and exclude settlement at the entry hour. As in
    M15.20 a stop's opening mark and subsequent fill are separate curve points.
    """
    order, bars, f, _, _ = row
    if not isinstance(start, (int, np.integer)) or not 1 <= start <= 108:
        raise ValueError("Need a post-entry open plus 12 complete hours")
    end = start + 12
    a = bars[start:end]
    if len(a) != 12 or len(f) <= end:
        raise ValueError("Incomplete price or funding window")
    entry = a[0, 0]
    fee = bp / 10000.
    credit = (f[start] - f[start:end+1]) * order.entry / entry
    stops = entry * np.maximum(.90, (.90 + fee - credit[:-1]) / (1 - fee))
    hit = np.flatnonzero(a[:, 2] <= stops)
    if hit.size:
        t = int(hit[0])
        px = min(a[t, 0], stops[t]) * (1 - slip / 10000.)
        reason = "stop"
    else:
        t = 12
        px = order.exit if end == 120 else bars[end, 0]
        reason = "expiry"
    marks = np.r_[a[:t+1, 0], px] / entry
    curve = 250 * (marks - 1 + credit[np.minimum(np.arange(len(marks)), t)] - fee)
    curve[-1] -= 250 * fee * marks[-1]
    result = dict(hour=t, price=250*(px/entry - 1), credit=250*credit[t],
                  fees=250*fee*(1 + px/entry), net=curve[-1])
    return curve, result, reason
