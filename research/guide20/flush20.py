"""Hourly liquidation-reversal proxy. No inference about actual liquidations or news.

Caller validates OHLCV and funding coverage and supplies contiguous bars. Funding
keys are settlement times and OI keys are close times in whole UTC seconds.
"""
from bisect import bisect_left
from collections import Counter
from math import isfinite
from statistics import median

H = 3600


def _exit(bars, rates, i, side, stop, target):
    """Stop has priority on ambiguous bars. No favorable gap improvement."""
    funding = 0.
    for j in range(i, i + 12):
        ts, o, h, l, close, _ = bars[j]
        if j > i and ts in rates:
            funding -= side * rates[ts] * bars[j-1][4]
        worst, best = (l, h) if side == 1 else (h, l)
        if side * (worst - stop) <= 0:
            return ts, min(o, stop) if side == 1 else max(o, stop), funding, 'stop'
        if side * (best - target) >= 0:
            return ts, target, funding, 'target'
    return ts, close, funding, 'time'


def scan(bars, rates, oi):
    """Return (trades, funnel). Matching uses identical OI availability in both arms.

    Earliest confirmed entry wins, then oldest shock. One trade per market/arm
    through its entire exit bar. Omit starts without a full twelve-hour horizon.
    """
    if any(b[0]-a[0] != H for a, b in zip(bars, bars[1:])):
        raise ValueError('noncontiguous hourly bars')
    settlements = sorted(rates)
    candidates = []
    counts = Counter(dict(shock=0, covered=0, oi_drop=0, confirmed=0,
                          eligible=0, flush=0, noOI=0))
    for i in range(21, len(bars)):
        ts, o, h, l, c, volume = bars[i]
        # Prior 20 true ranges, excluding the event itself.
        atr = sum(max(bars[k][2], bars[k-1][4]) - min(bars[k][3], bars[k-1][4])
                  for k in range(i-20, i)) / 20
        med = median(b[5] for b in bars[i-20:i])
        if atr <= 0 or med <= 0 or abs(o-c) <= 3*atr or volume <= 3*med:
            continue
        counts['shock'] += 1
        series = [oi.get(ts + k*H) for k in range(-3, 2)]
        if any(x is None or not isfinite(x) or x <= 0 for x in series):
            continue
        counts['covered'] += 1
        drop = series[-1] <= .95 * series[0]
        counts['oi_drop'] += int(drop)
        side = 1 if c < o else -1
        if side == -1:
            idx = bisect_left(settlements, ts) - 1
            if idx < 0 or not rates[settlements[idx]] < 0:
                counts['short_veto'] += 1
                continue
        for j in range(i+1, min(i+7, len(bars))):
            boundary = bars[j-1][2 if side == 1 else 3]
            if side * (bars[j][4] - boundary) > 0:
                counts['confirmed'] += 1
                candidates.append((j+1, i, side, (l if side == 1 else h) - side*.25*atr, drop))
                break

    trades = []
    occupied = {'flush': -1, 'noOI': -1}
    for k, i, side, stop, drop in sorted(candidates):
        if k+12 > len(bars):
            counts['truncated'] += 1
            continue
        start, entry = bars[k][:2]
        target = bars[i][1]
        distance = side*(entry-stop)
        if stop <= 0 or side*(target-entry) <= 0 or distance <= 0:
            counts['geometry'] += 1
            continue
        if .0016*entry >= .10*distance:
            counts['cost'] += 1
            continue
        counts['eligible'] += 1
        for lane in ('flush', 'noOI') if drop else ('noOI',):
            if start <= occupied[lane]:
                counts['busy_' + lane] += 1
                continue
            end, px, funding, reason = _exit(bars, rates, k, side, stop, target)
            occupied[lane] = end
            counts[lane] += 1
            trades.append(dict(lane=lane, start=start, end=end, side=side,
                               entry=entry, exit=px, stop=stop, funding=funding,
                               event=bars[i][0], reason=reason))
    return trades, dict(counts)
