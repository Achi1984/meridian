"""Fixed historical comparisons. No execution or account interface."""
import json
import os
import sys
from pathlib import Path
from statistics import median
from math import fsum

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'lab195'))
from early import BAR, DAY, COINS, FEE, NOTIONAL, year_loader, history, exit_fill

HOURS = {'control':4, 'h24':24, 'h48':48, 'h72':72,
         'scale':48, 'retest':48, 'partial':48}
SPAN = 72 * 4


def opportunities(bars, first):
    i = first
    while i + SPAN <= len(bars):
        prev = bars[i-1]
        level = max(b['high'] for b in bars[i-25:i-1])
        if (prev['close'] > level and prev['volume'] > 0 and
                prev['volume'] >= 2*median(b['volume'] for b in bars[i-97:i-1])):
            move = prev['close']/bars[i-97]['close']-1
            phase = 'up' if move >= .02 else 'down' if move <= -.02 else 'flat'
            yield i, level, phase
            i += SPAN
        else:
            i += 1


def trade(window, rates, mode, level, phase):
    hold = mode == 'hold'
    if not hold:
        window = window[:4*HOURS[mode]]
    begin = 0
    if mode == 'retest':
        begin = next((i+1 for i,b in enumerate(window[:16])
                      if b['low'] <= level <= b['close']), None)
        if begin is None:
            return None, []
    anchor = window[begin]['open']
    stop = anchor*.985
    pending = NOTIONAL/2 if mode == 'scale' else NOTIONAL
    quantity = cash = cost = funding = 0.
    added = reduced = False
    fills, marks = [], []
    reason = 'time'

    def fill(q, price):
        nonlocal quantity, cash, cost
        fills.append([b['time'], q, price])
        quantity += q
        cash -= q*price
        cost += abs(q)*price*FEE

    for j in range(begin,len(window)):
        b = window[j]
        op = b['open']
        funding -= quantity*op*rates.get(b['time'],0.)
        if quantity and not hold and op <= stop:
            fill(-quantity,op)
            reason = 'gap'
            break
        if pending:
            fill(pending/op,op)
            pending = 0.
        if not hold:
            px = exit_fill(1,stop,b)
            if px is not None:
                fill(-quantity,px)
                reason = 'stop'
                break
        if mode == 'scale' and not added and b['close'] >= anchor*1.01:
            pending = NOTIONAL/2
            added = True
        if mode == 'partial' and b['high'] >= anchor*1.02:
            if not reduced:
                fill(-quantity/2,anchor*1.02)
                reduced = True
        if j == len(window)-1:
            fill(-quantity,b['close'])
            break
        if reduced:
            stop = max(stop,b['high']*.99)
        marks.append(cash+quantity*b['close']+funding-cost)
    net = cash+funding-cost
    marks.append(net)
    return dict(at=window[begin]['time'],end=b['time'],phase=phase,reason=reason,
                gross=cash,cost=cost,funding=funding,net=net,fills=fills), marks


def summarize(rows, changes):
    sums = {k:fsum(t[k] for t in rows) for k in ('gross','net','cost','funding')}
    equity = peak = 1000.
    dd = 0.
    for delta in changes:
        equity += delta
        peak = max(peak,equity)
        dd = max(dd,100*(peak-equity)/peak)
    if abs(equity-1000-sums['net']) > 1e-6:
        raise ValueError('equity mismatch')
    best = sorted((t['net'] for t in rows if t['net']>0), reverse=True)[:3]
    return dict(**sums,count=len(rows),stress=sums['net']-sums['cost'],
                without3=sums['net']-fsum(best),dd_pct=dd,
                phase={p:fsum(t['net'] for t in rows if t['phase']==p)
                       for p in ('up','flat','down','hold')})


def panel(data,start,end):
    n = (end-start)//BAR
    rows = {m:[] for m in [*HOURS,'hold']}
    changes = {m:[0.]*n for m in rows}
    for coin,(bars,rates) in data.items():
        first = (start-bars[0]['time'])//BAR
        bars = bars[:first+n]
        if first < 97 or [b['time'] for b in bars[first-97:]] != list(range(start-97*BAR,end,BAR)):
            raise ValueError('incomplete bars')
        slots = list(opportunities(bars,first))
        for mode in rows:
            for i,level,phase in ([(first,None,'hold')] if mode=='hold' else slots):
                t,marks = trade(bars[i:] if mode=='hold' else bars[i:i+SPAN],
                                rates,mode,level,phase)
                if t is None:
                    continue
                rows[mode].append(dict(t,coin=coin,signal_at=bars[i-1]['time'],level=level))
                last = 0.
                for k,v in enumerate(marks,(t['at']-start)//BAR):
                    changes[mode][k] += v-last
                    last = v
    stats = {m:summarize(rows[m],changes[m]) for m in rows}
    for m in HOURS:
        s = stats[m]
        s['screen'] = (min(s['net'],s['stress'],s['without3'])>0 and
                       s['net']>stats['hold']['net'] and s['dd_pct']<stats['hold']['dd_pct'])
    return dict(start=start,end=end,summary=stats,trades=rows)


def main(year):
    if year not in ('older','recent'):
        raise ValueError(year)
    end = history.END - (365*DAY if year=='older' else 0)
    loader = year_loader(end)
    data,sources = {},{}
    for c in COINS:
        bars,rates,_,sources[c] = loader.load(c)
        data[c] = bars,rates
    result = dict(commit=os.environ['GITHUB_SHA'],sources=sources)
    for name,days in [('year',365),('tail',110)]:
        result[name] = panel(data,end-days*DAY,end)
        for m,s in result[name]['summary'].items():
            print(name,m,json.dumps(s))
    Path(year+'.json').write_text(json.dumps(result,allow_nan=False))


if __name__ == '__main__':
    main(sys.argv[1])
