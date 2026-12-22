"""Frozen #2286 event study. All P&L in bp of entry notional."""
from collections import defaultdict
from datetime import date
from itertools import product
from math import isclose, isfinite
from statistics import fmean, median

MARKETS = ('NQ', 'ES', 'BTC', 'ETH', 'XAU', 'USD')
KINDS = ('CPI', 'NFP', 'FED')
HORIZONS = (15, 1, 5, 30, 60, 240)
PERIODS = ('2020-23', '2024-26')
SURPRISES = ('higher', 'lower', 'equal', 'unknown')
STRATEGIES = ('continue', 'reverse', 'overreaction')


def _cost(market, entry, exit_price):
    if market in ('NQ', 'ES'):
        point = 20 if market == 'NQ' else 50
        return 2 * (2.50 / point + 4 * .25) * 10000 / entry
    per_side = {'BTC': 10, 'ETH': 10, 'XAU': 5, 'USD': 2}[market]
    return per_side * (1 + exit_price / entry)


def _funding(event, start, end, entry):
    if event['market'] not in ('BTC', 'ETH'):
        return 0.
    if event.get('funding') is None:
        return None
    paid = 0.
    seen = set()
    for offset, rate, mark in event['funding']:
        if not isfinite(offset) or offset in seen:
            raise ValueError('invalid funding timeline')
        seen.add(offset)
        if start < offset <= end:
            if mark is None or rate is None:
                return None
            if not (isfinite(mark) and mark > 0 and isfinite(rate)):
                raise ValueError('invalid funding inputs')
            paid += rate * mark / entry * 10000
    return paid


def _over(move):
    return abs(move) >= 50 or isclose(abs(move), 50, rel_tol=0, abs_tol=1e-10)


def _summary(rows):
    out = {'n': len(rows)}
    for side in ('long', 'short'):
        values = [r['stress_bp'] for r in rows if r['side'] == side]
        out[side] = len(values)
        out[side + '_stress_bp'] = fmean(values) if values else None
    for level in ('net', 'stress'):
        values = sorted(r[level+'_bp'] for r in rows)
        out[level+'_bp'] = fmean(values) if values else None
        out[level+'_ex5_bp'] = fmean(values[:-5]) if len(values) > 5 else None
    out['status'] = ('too_small' if min(out['long'], out['short']) < 10 else
                     'pass' if min(out['long_stress_bp'], out['short_stress_bp'],
                                   out['stress_ex5_bp']) > 0 else 'failed')
    return out


def _reaction(values):
    return dict(mean_bp=fmean(values) if values else None,
                median_bp=median(values) if values else None,
                mean_abs_bp=fmean(map(abs, values)) if values else None,
                up=sum(x > 0 for x in values), down=sum(x < 0 for x in values),
                flat=values.count(0), overreaction=sum(_over(x) for x in values))


def run(events):
    """bars[0] precedes release. bars[1] opens at release, bars[t] closes at +t.
    observed counts complete reactions, tradable requires a complete price path
    through exit and funding coverage, n additionally requires a valid signal.
    ALL pools event types at each horizon separately. Surprise never selects trades.
    """
    ledger, summary, reactions = [], [], []
    counts, tradable = defaultdict(int), defaultdict(int)
    moves, trades = defaultdict(list), defaultdict(list)
    seen = set()
    for e in events:
        m, k, day, surprise = (e[f] for f in ('market', 'kind', 'day', 'surprise'))
        d = date.fromisoformat(day)
        if (m not in MARKETS or k not in KINDS or surprise not in SURPRISES
                or d.isoformat() != day or not '2020-01-01' <= day <= '2026-12-21'):
            raise ValueError('invalid event key')
        if (m, k, day) in seen:
            raise ValueError('duplicate event')
        seen.add((m, k, day))
        period = PERIODS[int(d.year >= 2024)]
        bars = e['bars']
        stop = 0
        for bar in bars:
            if bar is None:
                break
            if len(bar) != 2 or not all(isfinite(x) and x > 0 for x in bar):
                raise ValueError('invalid prices')
            stop += 1
        for t in HORIZONS:
            keys = [(m, kind, t, period, s) for kind, s in
                    product((k, 'ALL'), (surprise, 'ALL'))]
            for key in keys:
                counts[key] += 1
            if stop <= t:
                continue
            move = (bars[t][1] - bars[0][1]) * 10000 / bars[0][1]
            for key in keys:
                moves[key].append(move)
            start, end = t+1, t+61  # minutes since release
            if stop <= end+1:
                continue
            entry, exit_price = bars[start+1][0], bars[end+1][0]
            funding = _funding(e, start, end, entry)
            if funding is None:
                continue
            for key in keys:
                tradable[key] += 1
            if not move:
                continue
            cost = _cost(m, entry, exit_price)
            for strategy in STRATEGIES:
                if strategy == 'overreaction' and not _over(move):
                    continue
                sign = (1 if move > 0 else -1) * (1 if strategy == 'continue' else -1)
                gross = sign * (exit_price - entry) * 10000 / entry
                paid = sign * funding
                row = dict(day=day, market=m, kind=k, minutes=t, period=period,
                           surprise=surprise, strategy=strategy, move_bp=move,
                           entry=entry, exit=exit_price, side='long' if sign > 0 else 'short',
                           gross_bp=gross, cost_bp=cost, funding_paid_bp=paid,
                           net_bp=gross-cost-paid, stress_bp=gross-2*cost-paid)
                ledger.append(row)
                for kind in (k, 'ALL'):
                    trades[m, kind, t, period, strategy].append(row)

    for m, k, t in product(MARKETS, (*KINDS, 'ALL'), HORIZONS):
        pairs = defaultdict(list)
        for period in PERIODS:
            base = (m, k, t, period)
            for s in (*SURPRISES, 'ALL'):
                key = base + (s,)
                group = dict(market=m, kind=k, minutes=t, period=period,
                             events=counts[key], observed=len(moves[key]), tradable=tradable[key])
                reactions.append(dict(**group, surprise=s, **_reaction(moves[key])))
                if s == 'ALL':
                    for strategy in STRATEGIES:
                        pairs[strategy].append(dict(**group, strategy=strategy,
                                                    **_summary(trades[base+(strategy,)])))
        for pair in pairs.values():
            passed = all(row['status'] == 'pass' for row in pair)
            summary.extend(dict(**row, both_pass=passed) for row in pair)
    return ledger, summary, reactions
