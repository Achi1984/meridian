"""M15.53–54 short replay with a fixed horizon and optional early stop."""
import numpy as np


def short(row, hours, bp, slip, early=False):
    """Return the 250 USDT mark curve and cost attribution as in M15.20."""
    r, bars, funding, _, _ = row
    if hours not in (24, 48, 72, 120, 168) or hours > len(bars):
        raise ValueError('Unsupported or incomplete holding period')
    if len(funding) != len(bars) + 1:
        raise ValueError('Funding must include the expiry hour')
    fee = bp / 10000
    cap = np.full(hours, 1.10)
    if early:
        cap[:6] = 1.05
    # Funding credits cannot widen the nominal adverse-move cap.
    net = (cap - fee + funding[:hours]) / (1 + fee)
    level = r.entry * np.clip(net, 0., cap)
    hits = np.flatnonzero(bars[:hours, 1] >= level)
    if hits.size:
        t = int(hits[0])
        px = max(level[t], bars[t, 0]) * (1 + slip / 10000)
    else:
        t = hours
        px = r.exit if hours == len(bars) else bars[hours, 0]
    # Stops use an extra fill mark, releasing the slot on the next boundary.
    marks = np.r_[bars[:min(t + 1, hours), 0], px] / r.entry
    curve = 250 * (1 - marks + funding[np.minimum(np.arange(len(marks)), t)] - fee)
    curve[-1] -= 250 * fee * marks[-1]
    result = dict(hour=t, price=250*(1 - px/r.entry), credit=250*funding[t],
                  fees=250*fee*(1 + px/r.entry), net=curve[-1])
    return curve, result
