"""Indicative QF71 order-book checks. Never infer a fill or a tradable signal."""
from decimal import Decimal as D
from math import isfinite

MIN = 60_000
SPEC = {'ALGO-120': ('ALGO', 10, D('.0007')), 'ALGO-240': ('ALGO', 10, D('.0007')),
        'WLD': ('WLD', 1, D('.0008'))}


def _positive(v):
    if type(v) not in (int, float, str, D):
        raise ValueError('bad number')
    d = D(str(v))
    if not d.is_finite() or not 0 < d or not isfinite(float(d)):
        raise ValueError('bad number')
    return d


def _levels(book, key):
    levels = book[key]['levels']
    if len(levels) != 20:
        raise ValueError('incomplete depth')
    rows = []
    for p, n in levels:
        p, n = _positive(p), _positive(n)
        if n != n.to_integral_value() or rows and (
                p <= rows[-1][0] if key == 'asks' else p >= rows[-1][0]):
            raise ValueError('invalid level')
        rows.append((p, int(n)))
    return rows


def _first(rows, asset, known):
    slot = known // MIN * MIN
    chosen = None
    conflict = False
    for r in rows:
        if r['ms'] != slot:
            continue
        b = r['obs'].get(asset + ':book')
        if b is None:
            continue
        req = b['request']
        if type(req) is not int:
            raise ValueError('request')
        if req <= known or req >= slot + MIN:
            continue
        if chosen is None or req < chosen[1]['request']:
            chosen = r, b
            conflict = False
        elif req == chosen[1]['request'] and b != chosen[1]:
            conflict = True
    if chosen is None:
        return None
    r, b = chosen
    if (conflict or r['schema'] != 1 or 'gap' in b
            or any(type(v) is not int for v in (r['ms'], r['start'], b['received'], b['asof']))
            or not slot <= r['start'] <= b['request'] <= b['received'] < slot + MIN
            or not known < b['asof'] <= b['received']):
        raise ValueError('unusable first book')
    return b


def assess(rows, arm, action, position_side, known, nominal, reference, *, contracts=None):
    """First post-receipt request, same UTC minute. No fallback on a bad quote.

    Nominal is a gross budget, fees reported separately. Standalone sizing
    rounds down at the journal price. A paired exit supplies the entry count.
    Position side denotes the original position even on exit.
    """
    if (arm not in SPEC or action not in ('entry', 'exit') or type(position_side) is not int
            or position_side not in (-1, 1) or arm != 'WLD' and position_side != 1
            or contracts is not None and (action != 'exit' or type(contracts) is not int or contracts <= 0)):
        raise ValueError('invalid leg')
    asset, unit, fee = SPEC[arm]
    sign = position_side if action == 'entry' else -position_side
    key = 'asks' if sign == 1 else 'bids'
    result = dict(status='no_book', side=key, unit=unit, contracts=None,
                  fill=None, actual_slippage=None)
    if known is None:
        return result
    if type(known) is not int or known < 0:
        raise ValueError('invalid receipt')
    budget, ref = _positive(nominal), _positive(reference)
    wanted = contracts if contracts is not None else int(budget // (unit * ref))
    result['target_contracts'] = wanted
    if not wanted:
        return dict(result, status='below_lot')
    try:
        book = _first(rows, asset, known)
        if book is None:
            return result
        asks, bids = _levels(book, 'asks'), _levels(book, 'bids')
        a, b = asks[0][0], bids[0][0]
        if b >= a:
            raise ValueError('crossed')
        levels = asks if sign == 1 else bids
        result.update(request=book['request'], received=book['received'], asof=book['asof'],
                      spread_bp=float(20000*(a-b)/(a+b)),
                      available_contracts=sum(n for _, n in levels))
        remaining, gross = wanted, D(0)
        for price, lots in levels:
            take = min(lots, remaining)
            gross += price * unit * take
            remaining -= take
            if not remaining:
                break
        if remaining:
            return dict(result, status='insufficient_depth', missing_contracts=remaining)
        average = gross / (wanted * unit)
        metrics = dict(notional=float(gross), vwap=float(average), fee=float(fee*gross),
                       impact_bp=float(sign*10000*(average/levels[0][0]-1)),
                       adverse_bp=float(sign*10000*(average/ref-1)))
        if not all(map(isfinite, metrics.values())):
            raise ValueError('invalid metrics')
        if action == 'entry' and gross > budget:
            return dict(result, status='over_nominal', **metrics)
        return dict(result, status='quoted', contracts=wanted, **metrics)
    except (ValueError, KeyError, TypeError, ArithmeticError, AttributeError):
        return dict(result, status='invalid_book')
