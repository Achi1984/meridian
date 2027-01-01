"""Independent WT36 baseline replay. Price gaps execute, funding gaps quarantine."""
from math import fsum, isclose
from itertools import zip_longest


def _signals(data, start, end):
    btc = data['BTC']
    for k in range(start - 1, end - 1):
        up = btc[k][3] > btc[k-4][3]
        if btc[k][3] == btc[k-4][3]:
            continue
        best = 0.
        chosen = None
        for symbol in sorted(set(data) - {'BTC'}):
            bars = data[symbol]
            price, size = bars[k][3:5]
            total = bars[k-1][4] + bars[k-2][4]
            if total <= 0 or size < 1.25 * total or size / total <= best:
                continue
            if up and all(price > x[1] for x in bars[k-20:k]):
                chosen = (k+1, symbol, 1)
            elif not up and all(price < x[2] for x in bars[k-20:k]):
                chosen = (k+1, symbol, -1)
            else:
                continue
            best = size / total
        if chosen:
            yield chosen


def _replay(data, start, end):
    available = start
    for j, s, d in _signals(data, start, end):
        if j < available:
            continue
        bars = data[s]
        p = bars[j][0]
        stop, target = (p*.985, p*1.025) if d > 0 else (p*1.015, p*.975)
        for i in range(j, end):
            o, h, l, c = bars[i][:4]
            if (o <= stop if d > 0 else o >= stop):
                q, reason = o, 'gap'
            elif (o >= target if d > 0 else o <= target):
                q, reason = target, 'tp'
            elif (l <= stop if d > 0 else h >= stop):
                q, reason = stop, 'sl'
            elif (h >= target if d > 0 else l <= target):
                q, reason = target, 'tp'
            elif i == end-1:
                q, reason = c, 'end'
            else:
                continue
            yield j, i, s, d, p, q, reason
            available = i+1
            break


def check(data, funding, gaps, start, end, trades):
    """Match every execution and return an independently settled 1%-risk balance.

    [start, end) indexes synchronized bars. Supply one rate map and one set
    of missing settlement indices per altcoin, empty for an unfunded test.
    """
    if start < 21 or end <= start or any(len(b) < end for b in data.values()):
        raise ValueError('Insufficient WT36 history or invalid interval')
    cash = 150.
    pairs = zip_longest(_replay(data, start, end), trades)
    for n, (ref, actual) in enumerate(pairs, 1):
        if (ref is None or actual is None or len(actual) != 7
                or tuple(actual[:4]) != ref[:4] or actual[6] != ref[6]
                or not all(isclose(actual[k], ref[k], rel_tol=1e-12) for k in (4, 5))):
            raise AssertionError(('WT36 trade', n, ref, actual))
        j, i, s, d, p, q, _ = ref
        held = range(j+1, i+1)
        if any(t in gaps[s] for t in held):
            continue
        units = cash * .01 / (.015 * p)
        carry = fsum(data[s][t][0] * funding[s][t] for t in held if t in funding[s])
        cash += units * (d * (q - p - carry) - .0007 * (p + q))
        cash = max(cash, 0.)
    return cash
