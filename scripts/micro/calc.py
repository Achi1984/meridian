"""Sunday reopening study #2280. Run separately per data series."""
from datetime import date
from itertools import product
from math import isclose, isfinite
from statistics import fmean

POINT = {'NQ': 20, 'ES': 50}
MINUTES = (1, 5, 15, 30)
PERIODS = ('2022-24', '2025-26')
GROUPS = ('primary', 'strong', 'all')
SIDES = {'reverse': -1, 'continue': 1}


def groups(event):
    r = abs(event['eth'])
    if not isfinite(r):
        raise ValueError('ETH')
    if r:
        yield 'all'
    # Tolerate rounding of an exact 2% price ratio.
    if r >= 0.02 or isclose(r, 0.02, rel_tol=0, abs_tol=1e-15):
        yield 'strong'
        if event['high'] and event['rising']:
            yield 'primary'


def mean(rows, field):
    return fmean(r[field] for r in rows) if rows else None


def run(events):
    """Use Sunday 18:00 NY as index 0. Missing bars are None, never compacted."""
    ledger, summary = [], []
    seen = set()
    grid = product(POINT, MINUTES, GROUPS, SIDES, PERIODS)
    buckets = {key: [] for key in grid}
    missing = dict.fromkeys(buckets, 0)
    eligible = dict.fromkeys(buckets, 0)
    for event in events:
        market, day, bars = event['market'], event['day'], event['bars']
        d = date.fromisoformat(day)
        if d.weekday() != 6 or not '2022-01-01' <= day <= '2026-12-21':
            raise ValueError(day)
        if (market, day) in seen:
            raise ValueError('duplicate Sunday')
        seen.add((market, day))
        period = PERIODS[int(d.year >= 2025)]
        point = POINT[market]
        sign = 1 if event['eth'] > 0 else -1
        for t, group, strategy in product(MINUTES, groups(event), SIDES):
            key = market, t, group, strategy, period
            eligible[key] += 1
            start = t + 1
            end = start + 60
            if len(bars) <= end or any(bar is None for bar in bars[:end+1]):
                missing[key] += 1
                continue
            opening, signal = bars[0][0], bars[t-1][1]
            # One part per thousand (10 bp), inclusive on the tick grid.
            if sign * (signal - opening) * 1000 < opening:
                continue
            entry, exit_px = bars[start][0], bars[end][0]
            side = sign * SIDES[strategy]
            gross = side * (exit_px - entry) * 10000 / entry
            cost = 2 * (2.50 + 2 * 0.25 * point) * 10000 / (entry * point)
            row = dict(day=day, market=market, minutes=t, group=group,
                       strategy=strategy, period=period, eth=event['eth'],
                       opening=opening, signal=signal, entry=entry, exit=exit_px,
                       side='long' if side > 0 else 'short', gross_bp=gross,
                       cost_bp=cost, net_bp=gross-cost, stress_bp=gross-2*cost)
            ledger.append(row)
            buckets[key].append(row)

    for (market, t, group, strategy, period), rows in buckets.items():
        key = market, t, group, strategy, period
        longs = sum(r['side'] == 'long' for r in rows)
        shorts = len(rows) - longs
        trimmed = sorted(rows, key=lambda r: r['stress_bp'])[:-3]
        trim = mean(trimmed, 'stress_bp')
        status = ('too_small' if min(longs, shorts) < 10 else
                  'nonpositive' if trim <= 0 else 'period_only')
        summary.append(dict(market=market, minutes=t, group=group,
                            strategy=strategy, period=period,
                            eligible=eligible[key], missing=missing[key],
                            n=len(rows), long=longs, short=shorts,
                            net_bp=mean(rows, 'net_bp'),
                            stress_bp=mean(rows, 'stress_bp'),
                            trim_bp=trim, status=status))
    return ledger, summary
