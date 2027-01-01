"""WT111–115. Offline WT60 exits, signed funding and per-side execution costs."""


def fills(d, price, opening, high, low):
    """Require a resting limit and strict trade-through within its only bar."""
    if d == 1:
        return low < price < opening
    if d == -1:
        return opening < price < high
    raise ValueError('direction must be +1 or -1')


def trade(bars, rates, gaps, j, end, d, passive=False):
    """Return (last occupied bar, status, net, stress) for [j, end).

    Returns are fractions of account equity. Misses and quarantined positions
    have no attributable return. The latter retain occupancy up to model exit.
    """
    if d not in (-1, 1) or not int(passive) <= j < end <= len(bars):
        raise ValueError('invalid direction or interval')
    p = bars[j-1][3] if passive else bars[j][0]
    if bars[j][4] <= 0:
        return j, 'missing', None, None
    if passive and not fills(d, p, *bars[j][:3]):
        return j, 'miss', None, None
    stop = p * (1 - d * .015)
    target = p * (1 + d * .025)
    missing = False
    carry = 0.
    for i in range(j, end):
        o, h, l, c, volume = bars[i][:5]
        if volume <= 0:
            missing = True
        if i > j:
            if i in gaps:
                missing = True
            carry += o * rates.get(i, 0.)
        adverse, favorable = (l, h) if d == 1 else (h, l)
        if i > j and d * (o - stop) <= 0:
            q, reason = o, 'gap'
        elif i > j and d * (o - target) >= 0:
            q, reason = target, 'tp'
        elif d * (adverse - stop) <= 0:
            q, reason = stop, 'sl'
        elif not (passive and i == j) and d * (favorable - target) >= 0:
            q, reason = target, 'tp'
        elif i == end - 1:
            q, reason = c, 'end'
        else:
            continue
        if missing:
            return i, 'missing', None, None
        gain = d * (q - p - carry) / p
        fee = (.0002 if passive else .0007) + .0007 * q / p
        return i, reason, (gain - fee) * 2/3, (gain - 2*fee) * 2/3
    raise AssertionError('unclosed trade')
