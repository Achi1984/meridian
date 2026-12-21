"""V12.78, research-only selection at entry open i, all inputs strictly earlier.

Require the signal candle to have at least twice the median contract volume
of the preceding 96 quarters and at most twice their median absolute body
return per contract. This is a relative price-impact proxy within one market,
not an order-book depth estimate. Reject BTC losses beyond 1% in four hours.
No ranking by future PnL. Missing or misaligned history invalidates the test.
"""
from math import isfinite
from statistics import median

BAR = 900_000


def select(bars, btc, i):
    if i < 97 or i > min(len(bars), len(btc)):
        raise ValueError('missing pre-entry history')
    window = bars[i-97:i]
    for k, b in enumerate(window):
        if (b['time'] != window[0]['time'] + k*BAR or b['time'] % BAR
                or not all(isfinite(b[v]) and b[v] > 0 for v in ('open', 'close', 'volume'))):
            raise ValueError('invalid market history')
    regime = btc[i-16:i]
    for b, reference in zip(window[-16:], regime):
        if (reference['time'] != b['time']
                or not all(isfinite(reference[v]) and reference[v] > 0 for v in ('open','close'))):
            raise ValueError('invalid BTC history')

    def impact(b):
        return abs(b['close']/b['open'] - 1) / b['volume']

    history, last = window[:-1], window[-1]
    return (last['volume'] >= 2*median(b['volume'] for b in history)
            and impact(last) <= 2*median(impact(b) for b in history)
            and regime[-1]['close'] >= .99*regime[0]['open'])
