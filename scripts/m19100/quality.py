"""Private ALGO paper diagnostics. Never substitute the later observer quote."""
import math
from capture import LOCK, guard


def decompose(trade, detail, samples):
    at = trade['exit']
    if not 0 <= at < LOCK:
        return None
    matches = [s for s in samples if s.get('last') == at and 'bid' in s]
    if len(matches) != 1:
        return None
    book = matches[0]
    quote, bid, ask = (book.get(k) for k in ('quote', 'bid', 'ask'))
    if not all(type(v) in (float, int) and math.isfinite(v) for v in (quote, bid, ask)):
        return None
    if not 0 <= at - quote <= 10000 or not 0 < bid < ask:
        return None
    mid = (bid + ask) / 2
    q = trade['qty']
    parts = dict(move_usdt=q*(mid-detail['benchmark_open']),
                 spread_usdt=q*(bid-mid), depth_usdt=q*(trade['bid']-bid))
    if not math.isclose(math.fsum(parts.values()), detail['execution_residual_usdt'],
                        abs_tol=1e-7, rel_tol=0):
        raise ValueError('exit quote reconciliation')
    return parts


def enrich(result, state, samples, now):
    guard(now)
    for name, account in result.items():
        trades = {p['signal']: p for p in state['accounts'][name]['trades']}
        measured = []
        for row in account['rows']:
            detail = row.get('exit_detail', {})
            if detail.get('status') != 'split':
                continue
            trade = trades[row['signal']]
            parts = decompose(trade, detail, samples)
            detail['quote_parts'] = parts
            if parts is not None:
                measured.append(parts)
        account['quote_pairs'] = len(measured)
        account['quote_totals'] = ({
            k: math.fsum(p[k] for p in measured) for k in measured[0]
        } if measured and len(measured) == account['pairs'] and account['exit_totals'] else None)
