"""Research-only V12.41 sizing and V12.42 evidence checks. No execution adapter."""
from math import fsum, isfinite


def _reasons(row, window):
    if row is None:
        return ['missing']
    n, days = row['n'], row['days']
    if (type(n) is not int or type(days) is not int or
            not 0 <= days <= min(n, 42 if window == 'early' else 18)):
        raise ValueError('invalid activity')
    if not n:
        return ['no_trades']
    values = [row[k] for k in ('net', 'stress', 'ex_best', 'dd')]
    if row['pf'] is not None:
        values.append(row['pf'])
    if any(type(x) not in (int, float) or not isfinite(x) for x in values) or row['dd'] < 0:
        raise ValueError('invalid performance')
    min_n, min_days = (30, 10) if window == 'early' else (10, 5)
    reasons = []
    if n < min_n or days < min_days:
        reasons.append('sample')
    if row['pf'] is None or row['pf'] < 1.3:
        reasons.append('profit_factor')
    if row['dd'] >= 100:
        reasons.append('closed_drawdown')
    reasons.extend(k for k in ('net', 'stress', 'ex_best') if row[k] <= 0)
    return reasons


def evaluate(rows):
    """Allocate five equal 200 USDT slots from the 1,000 USDT shadow budget.

    At most one slot per idea and one per asset. Rank by early stressed USDT
    excluding the best trade, then lower realized drawdown and stable key.
    Late outcomes never change weights or cause replacement. Scaling assumes
    proportional costs. Cash earns zero. No joint marked equity is inferred.
    """
    periods = {'early': {}, 'late': {}}
    for r in rows:
        key = '/'.join((r['coin'], r['idea'], r['variant']))
        if r['window'] not in periods or key in periods[r['window']]:
            raise ValueError('invalid window or duplicate')
        periods[r['window']][key] = r
    early, late = periods['early'], periods['late']
    blocked = {k: _reasons(r, 'early') for k, r in early.items()}
    ranked = sorted((k for k in early if not blocked[k]),
                    key=lambda k: (-early[k]['ex_best'], early[k]['dd'], k))
    weights, coins, ideas = {}, set(), set()
    for k in ranked:
        coin, idea = early[k]['coin'], early[k]['idea']
        if coin in coins or idea in ideas or len(weights) == 5:
            blocked[k].append('concentration_or_capacity')
            continue
        weights[k] = .2
        coins.add(coin)
        ideas.add(idea)

    decisions = {}
    for k in sorted(early.keys() | late.keys()):
        after = _reasons(late.get(k), 'late')
        row = early.get(k) or late[k]
        blockers = ['rank_snapshot_bias', 'no_forward_30d', 'multiple_tests',
                    'no_marked_drawdown', 'no_independent_release']
        if row['variant'].startswith('maker'):
            blockers.append('simulated_fill')
        if sum(w.get(k, {}).get('n', 0) for w in periods.values()) < 100:
            blockers.append('under_100')
        before = blocked.get(k, ['missing'])
        decisions[k] = dict(early=before, late=after, blockers=blockers,
                            watch_only=k in weights and not after, live=False)

    def realized(field):
        if not weights.keys() <= late.keys():
            return None
        return fsum(w * late[k][field] for k, w in weights.items() if late[k]['n'])

    return dict(weights=weights, cash=(5-len(weights))/5, late_net=realized('net'),
                late_stress=realized('stress'), decisions=decisions, live=False)
