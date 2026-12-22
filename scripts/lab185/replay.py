"""V12.181–185. Offline, paired, fixed 4h opportunity slots. No account access."""
from math import fsum
from statistics import median
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'lab180'))
from study import confirmed, _side, exit_fill, BAR, DAY

MODES = ('taker', 'maker', 'cost', 'phase', 'strong', 'deep')
NOTIONAL = 1000 / 3 / 4


def decisions(past, flow):
    direction = _side(past)
    if not direction or not confirmed(flow, direction):
        return {}
    inverse = -direction
    change = past[-1]['close'] / past[-97]['close'] - 1
    phase = (1 if change > 0 else -1) if abs(change) >= .02 else inverse
    sides = dict(taker=inverse, maker=inverse, phase=phase, deep=inverse)
    # Typical movement is a cost hurdle, not an expected profit.
    if median((b['high']-b['low']) / b['open'] for b in past[-96:]) >= .002:
        sides['cost'] = inverse
    if direction * (flow['buy_share'] - .5) >= .1 - 1e-12:
        sides['strong'] = inverse
    return sides


def fill(mode, side, limit, first):
    if mode == 'taker':
        return 'fill'
    if side * (first['open'] - limit) <= 0:
        return 'cross'
    extreme = first['low' if side == 1 else 'high']
    if side * (limit - extreme) <= (limit * .0002 if mode == 'deep' else 0):
        return 'miss'
    return 'fill'


def trade(mode, side, limit, bars, rates):
    first = bars[0]
    maker = mode != 'taker'
    status = fill(mode, side, limit, first)
    if status != 'fill' or rates is None:
        return status, None
    entry = limit if maker else first['open']
    qty = NOTIONAL / entry
    funding = 0.
    for i, bar in enumerate(bars):
        if i:
            funding -= side * qty * bar['open'] * rates.get(bar['time'], 0.)
        price = exit_fill(side, entry * (1-side*.015), bar)
        if price is not None:
            break
    if price is None:
        price = bars[-1]['close']
    gross = side * qty * (price-entry)
    cost = qty * (entry * (.0002 if maker else .0008) + price * .0008)
    return 'fill', dict(at=first['time'], end=bar['time'], side=side, entry=entry,
                        exit=price, gross=gross, cost=cost, funding=funding,
                        net=gross+funding-cost)


def replay(bars, rates, features, start, end):
    i = (start-bars[0]['time'])//BAR
    if i < 97 or [b['time'] for b in bars[i-97:i+(end-start)//BAR]] != list(range(start-97*BAR,end,BAR)):
        raise ValueError('incomplete history')
    slots = []
    for t in range(start, end-15*BAR, BAR):
        if slots and t < slots[-1]['at'] + 16*BAR:
            continue
        j = i + (t-start)//BAR
        sides = decisions(bars[j-97:j], features[t])
        if sides:
            slots.append(dict(at=t, outcomes={
                k: trade(k, s, bars[j-1]['close'], bars[j:j+16], rates)
                for k,s in sides.items()}))
    return slots


def counts(slots, mode):
    outcomes = [s['outcomes'][mode][0] for s in slots if mode in s['outcomes']]
    return dict(signals=len(outcomes), fills=outcomes.count('fill'),
                cross=outcomes.count('cross'), missed=outcomes.count('miss'))


def summarize(slots, mode):
    outcomes = [s['outcomes'][mode] for s in slots if mode in s['outcomes']]
    trades = [r for _,r in outcomes if r is not None]
    stats = counts(slots, mode)
    if len(trades) != stats['fills']:
        raise ValueError('funding unavailable')
    totals = {k:fsum(t[k] for t in trades) for k in ('gross','funding','cost','net')}
    winners = sorted((t['net'] for t in trades if t['net'] > 0), reverse=True)
    return dict(**totals, **stats,
                stress=totals['net']-totals['cost'], without3=totals['net']-fsum(winners[:3]),
                gross_bp=totals['gross']*10000/(NOTIONAL*len(slots)) if slots else None)


def verdict(summary):
    m, t = summary['maker'], summary['taker']
    if m['fills'] < 100:
        return 'Zu wenige Ausführungen'
    if m['net'] <= 0 or t['gross_bp']-m['gross_bp'] >= 6:
        return 'Hypothese verworfen'
    return 'Hypothese nicht verworfen, keine Freigabe'
