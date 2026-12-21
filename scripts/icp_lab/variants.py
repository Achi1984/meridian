"""V12.56–59. Long reversals, fixed 1000 USDT per simulated trade.

Inputs contain only closed quarter-hours, with verified funding coverage.
Each variant is independent, permits one open position, and starts flat.
No unsettled trade is included in realized results.
"""
from collections import defaultdict
import hashlib
from itertools import product
import json
from math import fsum, isfinite
from pathlib import Path
import sys
import zipfile

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from algo_lab.account import BAR, DAY, FEE, signal

ARCHIVE = '5dba9b5517ea388bb595a3708ed431cf150dafe72906ee36badc9065f68dcebe'
MINUTES = (15, 30, 45, 60, 90, 120)
RULES = ('plain', 'half', 'stop', 'half_stop')


def _trade(bars, rates, i, end, length, rule):
    first = bars[i]
    price = first['open']
    qty = 1000 / price
    remaining = qty
    cost = FEE * 1000
    gross = funding = 0.
    target, floor = price * 1.01, price * .99
    partial = stopped = False
    for j in range(i, min(i + length + 1, end)):
        b = bars[j]
        opening = b['open']
        if j != i:
            funding += remaining * opening * rates.get(b['time'], 0.)
        if j == i + length:
            # Scheduled open exit takes precedence over that bar's extremes.
            exit_price, free = opening, j
            break
        hit_stop = 'stop' in rule and b['low'] <= floor
        # Resolve ambiguous intrabar ordering adversely. A gap above the
        # target is known at the open and priced conservatively at target.
        if ('half' in rule and not partial and b['high'] >= target
                and (not hit_stop or opening >= target)):
            partial = True
            remaining = qty / 2
            gross += remaining * (target - price)
            cost += remaining * target * FEE
        if hit_stop:
            stopped = True
            exit_price, free = min(floor, opening), j + 1
            break
    else:
        return None, dict(at=first['time'], entry=price, due=first['time'] + length * BAR,
                          remaining=remaining, gross=gross, cost=cost, funding=funding)
    gross += remaining * (exit_price - price)
    cost += remaining * exit_price * FEE
    net = gross - cost - funding
    return dict(at=first['time'], gross=gross, cost=cost, funding=funding, net=net,
                stress=net-cost, partial=partial, stopped=stopped, free=free), None


def _metrics(rows, pending):
    days = defaultdict(float)
    for r in rows:
        days[r['at'] // DAY] += r['stress']
    totals = {k: fsum(r[k] for r in rows) for k in ('net','stress','gross','cost','funding')}
    return dict(**totals, n=len(rows), loss=sum(r['net'] < 0 for r in rows),
                partial=sum(r['partial'] for r in rows), stopped=sum(r['stopped'] for r in rows),
                ex_best=totals['stress'] - max((r['stress'] for r in rows), default=0.),
                ex_day=totals['stress'] - max(days.values(), default=0.), pending=pending)


def compare(bars, rates, btc, start, end):
    """Use [start, end) indices, consuming only the preceding 97 bars for warmup."""
    if not 97 <= start <= end <= min(len(bars),len(btc)):
        raise ValueError('window')
    if any(type(t) != int or t % BAR or not isfinite(r) or abs(r) >= 1
           for t,r in rates.items()):
        raise ValueError('funding')
    base = bars[start-97]['time']
    for i in range(start-97,end):
        for b in (bars[i],btc[i]):
            if (base % BAR or b['time'] != base + (i-start+97)*BAR
                    or not 0 < b['low'] <= min(b['open'], b['close'])
                    <= max(b['open'], b['close']) <= b['high']
                    or b['volume'] <= 0
                    or not all(isfinite(b[k]) for k in ('open','close','low','high','volume'))):
                raise ValueError('invalid or misaligned series')
    candidates = [(i, btc[i-1]['close'] <= .99 * btc[i-96]['open'])
                  for i in range(start,end) if signal(bars,i)]
    result = {}
    for market, minutes, rule in product(('all','down'), MINUTES, RULES):
        free, pending, rows = start, None, []
        for i, down in candidates:
            if i < free or (market == 'down' and not down):
                continue
            row, pending = _trade(bars,rates,i,end,minutes//15,rule)
            if pending is not None:
                break
            rows.append(row)
            free = row['free']
        result[f'{market}_{minutes}_{rule}'] = _metrics(rows,pending)
    return result


def history(path):
    if hashlib.sha256(Path(path).read_bytes()).hexdigest() != ARCHIVE:
        raise ValueError('unexpected archive')
    results = {}
    with zipfile.ZipFile(path) as z:
        btc = json.loads(z.read('archive/output/history.json'))['bars']
        for coin in ('ICP','ALGO'):
            raw = json.loads(z.read('alt-results/'+coin+'.json'))
            bars = raw['bars']
            rates = {int(t):r for t,r in raw['rates'].items()}
            if set(rates) != set(range(bars[0]['time'],bars[-1]['time']+BAR,32*BAR)):
                raise ValueError('historical funding coverage')
            results[coin] = dict(early=compare(bars,rates,btc,100,4032),
                                 late=compare(bars,rates,btc,4032,len(bars)))
    return results


if __name__ == '__main__':
    print(json.dumps(history(sys.argv[1]),allow_nan=False,indent=2))
