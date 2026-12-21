"""V12.162/163. Entry masks from completed UTC hours. No order placement.

The caller supplies validated USD-M candles. Relative base volume proxies
participation, not spread or available book depth. A BTC state change requires
two identical readings including the direction of a calm trend. Until a change
is confirmed the previous state applies. Start neutral in the warmup.
"""
from math import fsum, isfinite, log, sqrt
from statistics import median

BAR = 900_000
HOUR = 4*BAR
WARM = 5*24


def _hours(bars,start,end):
    cursor = start-WARM*HOUR
    hours = []
    batch = []
    for b in bars:
        t = b['time']
        if not start-WARM*HOUR <= t < end:
            continue
        if type(t) is not int or t != cursor or not isfinite(b['volume']) or b['volume'] <= 0:
            raise ValueError('incomplete or invalid signal bars')
        batch.append(b)
        cursor += BAR
        if len(batch)==4:
            hours.append((batch[0]['open'],max(x['high'] for x in batch),
                          min(x['low'] for x in batch),batch[-1]['close'],
                          fsum(x['volume'] for x in batch)))
            batch.clear()
    if cursor != end:
        raise ValueError('incomplete signal history')
    return hours


def _reading(closes,variance,i):
    # i indexes the decision hour, so i-1 just closed.
    now = closes[i-1]
    if now <= .96*closes[i-7]:
        return 'freefall', True
    if sqrt(fsum(variance[i-24:i])) >= .04:
        return 'nervous', False
    before = closes[i-25]
    if .99*before < now < 1.01*before:
        return 'ranging', False
    return 'calm', now < before


def filters(bars,btc,start,end):
    if (type(start) is not int or type(end) is not int or start >= end
            or start%HOUR or end%HOUR):
        raise ValueError('expected complete hours')
    asset = _hours(bars,start,end)
    closes = [h[3] for h in _hours(btc,start,end)]
    variance = [0.] + [log(b/a)**2 for a,b in zip(closes,closes[1:])]
    quality,regime,moods = set(),set(),{}
    state = ('ranging',False)
    previous = None
    for i in range(25,len(asset)):
        reading = _reading(closes,variance,i)
        if reading==previous:
            state = reading
        previous = reading
        if i < WARM:
            continue
        t = start+(i-WARM)*HOUR
        moods[t] = state[0]
        if state[1]:
            regime.add(t)
        o,h,l,c,v = asset[i-1]
        if c<o and c<=l+(h-l)/3 and v>=median(x[4] for x in asset[i-25:i-1]):
            quality.add(t)
    return quality,regime,moods
