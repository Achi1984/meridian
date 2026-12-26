"""M19.101 read-only. Split the gross exit-price term of M19.99, in USDT."""
import math

from audit import HORIZONS
from execution import LOCK, M, NAMES, Q, compare, guard


def split_exit(row, trade, series, last):
    """Use only the first traded open from a fully closed seven-minute window."""
    t = row['signal']
    due = trade['due']
    if trade['signal'] != t or due not in HORIZONS:
        raise ValueError('paper key or horizon')
    at = t + due * M
    if not at <= trade['exit'] <= last < LOCK:
        raise ValueError('invalid paper exit')
    if not 0 < trade['qty'] < math.inf or not 0 < trade['bid'] < math.inf:
        raise ValueError('invalid fill')
    if at + 7*M > last:
        return {'status': 'pending_window'}
    opens = series.get(at, {}).get('bars', {}).get('opens')
    if not isinstance(opens, list) or len(opens) != 7:
        return {'status': 'missing_window'}
    for lag, price in enumerate(opens):
        if price is None:
            continue
        if isinstance(price, bool) or not 0 < price < math.inf:
            raise ValueError('invalid benchmark')
        break
    else:
        return {'status': 'no_volume'}
    stamp = at + lag*M
    if row['reference_exit'] // Q == at // Q:
        if stamp != row['reference_exit'] or price != row['exit']:
            raise ValueError('inconsistent reference')
    q = trade['qty']
    horizon = q * (price - row['exit'])
    residual = q * (trade['bid'] - price)
    if not math.isclose(horizon + residual, row['parts']['exit_price'],
                        abs_tol=1e-7, rel_tol=0):
        raise ValueError('exit reconciliation')
    return dict(status='split', benchmark_ms=stamp, benchmark_open=price,
                horizon_usdt=horizon, execution_residual_usdt=residual,
                benchmark_after_fill=stamp > trade['exit'])


def analyze(state, series, now):
    guard(now)
    last = state['last']
    if not 0 <= last <= now or any(not 0 <= t <= now for t in series):
        raise ValueError('snapshot time')
    for s in state['signals']:
        if not 0 <= s['t'] <= last:
            raise ValueError('signal time')
    for name in NAMES:
        for p in state['accounts'][name]['trades']:
            if not p['signal'] + 5*M <= p['entry'] < p['signal'] + 6*M or not p['entry'] < p['exit'] <= last:
                raise ValueError('paper time')
    closed = {t: v for t, v in series.items() if t + 7*M <= now}
    result = compare(state, closed, now)
    for name, account in result.items():
        trades = {p['signal']: p for p in state['accounts'][name]['trades']}
        splits = []
        for row in account['rows']:
            if row['status'] != 'paired':
                continue
            if row['paper'] != 'filled':
                raise ValueError('unfilled pair')
            detail = split_exit(row, trades[row['signal']], series, now)
            row['exit_detail'] = detail
            if detail['status'] == 'split':
                splits.append(detail)
        account['split_pairs'] = len(splits)
        account['exit_totals'] = ({
            k: math.fsum(d[k] for d in splits)
            for k in ('horizon_usdt', 'execution_residual_usdt')
        } if splits and len(splits) == account['pairs'] and not account['unresolved'] else None)
    return result
