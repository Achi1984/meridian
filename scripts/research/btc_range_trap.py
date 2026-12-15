"""BTC-USDT spot candle study. Units are observed price levels, never fills."""
from collections import Counter
import json
from math import isfinite
import time

BAR = 900_000
DAY = 96 * BAR
LOOKBACK = 24
HORIZON = 8
FREEZE = 1_796_515_200_000  # 2026-12-06 00:00 UTC
END = FREEZE + 14 * DAY


def validate(rows):
    for i, row in enumerate(rows):
        t = row['timestamp']
        o, h, l, c = (row[k] for k in ('open', 'high', 'low', 'close'))
        if (type(t) is not int or t % BAR or row['closed'] is not True
                or (i and t != rows[i-1]['timestamp'] + BAR)
                or not all(isfinite(x) for x in (o, h, l, c))
                or not 0 < l <= min(o, c) <= max(o, c) <= h):
            raise ValueError('invalid or incomplete confirmed 15m candles')


def study(rows, start, end):
    """Measure midpoint touches after the signal close, up to eight subsequent bars."""
    validate(rows)
    episodes = []
    counts = Counter()
    for i in range(LOOKBACK, len(rows)):
        signal = rows[i]
        decision = signal['timestamp'] + BAR
        if not start <= decision < end:
            continue
        history = rows[i-LOOKBACK:i]
        low = min(row['low'] for row in history)
        high = max(row['high'] for row in history)
        mid = (low + high) / 2
        if not low < signal['close'] < mid:
            continue  # Price must still have room to recover after the close.
        group = 'sweep' if signal['low'] < low else 'inside_control'
        outcome = 'pending'
        future = rows[i+1:i+1+HORIZON]
        for bar in future:
            if bar['timestamp'] + BAR > end:
                break
            if bar['open'] >= mid:
                outcome = 'midpoint'
            elif bar['open'] < signal['low']:
                outcome = 'lower_low'
            else:
                reached = bar['high'] >= mid
                failed = bar['low'] < signal['low']
                if reached and failed:
                    outcome = 'ambiguous'
                elif reached:
                    outcome = 'midpoint'
                elif failed:
                    outcome = 'lower_low'
            if outcome != 'pending':
                break
        observed = sum(row['timestamp']+BAR <= end for row in future)
        if outcome == 'pending' and observed == HORIZON:
            outcome = 'expired'
        elif outcome == 'pending' and rows[-1]['timestamp'] + BAR >= end:
            outcome = 'censored'
        event = dict(group=group, decisionAt=decision, rangeLow=low, midpoint=mid,
                     rangeHigh=high, sweepLow=signal['low'], close=signal['close'],
                     outcome=outcome)
        if outcome in ('midpoint', 'lower_low', 'ambiguous'):
            event['outcomeKnownAt'] = bar['timestamp'] + BAR
        episodes.append(event)
        counts[group, outcome] += 1
    summary = {group: {k: counts[group, k] for k in
                       ('midpoint', 'lower_low', 'ambiguous', 'expired', 'pending', 'censored')}
               for group in ('sweep', 'inside_control')}
    return dict(start=start, endExclusive=end, counts=summary, observations=episodes)


if __name__ == '__main__':
    from btc_grid_paper import candles

    now = min(int(time.time()*1000), END)
    _, rows = candles(now, include_metadata=True)
    print(json.dumps(dict(instrument='OKX BTC-USDT spot', mode='candle observation',
                          through=rows[-1]['timestamp'] + BAR,
                          historical=study(rows, FREEZE - 7*DAY, FREEZE),
                          forward=study(rows, FREEZE, END)), allow_nan=False))
