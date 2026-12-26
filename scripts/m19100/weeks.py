"""M19.110–115. Offline only. Run with the M19.108 archive arguments."""
import csv
import json
import math
import sys
from collections import defaultdict
from datetime import datetime, timezone
from pathlib import Path
from statistics import mean

import cadence
from capital import quantity
from history import RULES, M, guard, value

NAMES = ('OI', 'Adaptive')
MODES = ('range', 'loss')


def weekly(trades):
    groups = defaultdict(list)
    for ts, pnl in trades:
        if type(ts) is not int or ts < 0 or type(pnl) not in (int,float) or not math.isfinite(pnl):
            raise ValueError('trade')
        guard(ts)
        iso = datetime.fromtimestamp(ts/1000,timezone.utc).isocalendar()
        groups[iso[:2]].append(pnl)
    return {k:math.fsum(v) for k,v in groups.items()}


def top5(groups):
    return sorted(groups,key=lambda w:(-groups[w],w))[:5]


def summarize(trades, excluded):
    groups = weekly(trades)
    best = top5(groups)
    equity = peak = 1000.
    by_exit = defaultdict(list)
    for ts,pnl in trades:
        by_exit[ts].append(pnl)
    dd = 0.
    for ts in sorted(by_exit):
        equity += math.fsum(by_exit[ts])
        peak = max(peak,equity)
        dd = max(dd,1-equity/peak)
    ranked = sorted(groups.values(),reverse=True)
    return dict(total=math.fsum(groups.values()), weeks=len(groups), n=len(trades),
                after_removal=[math.fsum(ranked[i:]) for i in range(1,min(6,len(ranked)))],
                own=math.fsum(v for k,v in groups.items() if k not in best) if len(groups)>5 else None,
                common=math.fsum(v for k,v in groups.items() if k not in excluded),
                dd_pct=100*dd, top=best)


def scale(bars):
    early = bars[:5]
    if len(early)!=5 or any(not 0 < b['low'] <= b['high'] < math.inf for b in early):
        raise ValueError('range')
    span = max(b['high'] for b in early)/min(b['low'] for b in early)-1
    return min(1.,.02/span) if span else 1.


def account(items, bp, mode, cap=1000.):
    cash = cap
    free = 0
    trades, factors = [], []
    for t,price,risk,end,units in items:
        if t+5*M < free:
            continue
        if mode == 'range':
            factor = risk
        elif mode == 'loss':
            factor = .5 if trades and trades[-1][1] < 0 else 1.
        elif isinstance(mode,float) and 0 < mode <= 1:
            factor = mode
        else:
            raise ValueError('mode')
        q = quantity(min(cash,cap)*factor,price,bp)
        pnl = units[bp]*q
        cash += pnl
        free = end
        trades.append((end,pnl))
        factors.append(factor)
    return trades, mean(factors)


def evaluate(items,bp):
    ledgers = {}
    factors = {}
    mix = []
    for name in NAMES:
        def add(key,mode):
            ledgers[key],factors[key] = account(items[name],bp,mode)
        add(name,1.)
        for mode in MODES:
            key = name+'_'+mode
            add(key,mode)
            add(key+'_fixed',factors[key])
        mix.extend(account(items[name],bp,1.,500.)[0])
    ledgers['Mix'] = mix
    common = top5(weekly(ledgers['OI']+ledgers['Adaptive']))
    data = {k:dict(**summarize(v,common),mean_factor=factors.get(k)) for k,v in ledgers.items()}
    return dict(common_top=common, overlap=len(set(data['OI']['top']) & set(data['Adaptive']['top'])),
                results=data),ledgers


def prepare(folder,ratesfile,paths):
    cadence.run(folder,ratesfile,paths)
    rates = {int(t):r for t,r in json.loads(ratesfile.read_bytes())['rates'].items()}
    guard(max(rates))
    rows = list(csv.DictReader((folder/'signals.csv').read_text(encoding='utf-8-sig').splitlines()))
    signals = [int(r['signal']) for r in rows]
    items = {n:[] for n in NAMES}
    for t,row in zip(signals,rows):
        guard(t+720*M)
        bars = json.loads((paths/f'{t}.json').read_bytes())
        price = bars[5]['open']
        risk = scale(bars)
        for name in NAMES:
            h = int(row[RULES[name]])
            _,lag = cadence.schedule(t,h,signals,[b['volume'] for b in bars[h:h+7]])
            if lag is None or bars[5]['volume'] <= 0:
                raise ValueError('missing price')
            j = h+lag
            units = {bp:value(t,bars,rates,5,j,price,bp) for bp in (7,14)}
            items[name].append((t,price,risk,t+j*M,units))
    return items


def qualifies(results,key):
    row = results[key]
    bases = NAMES if key=='Mix' else [key.split('_')[0]]
    if row['own'] is None or row['own']<=0 or row['common']<=0:
        return False
    if key!='Mix' and row['own'] <= results[key+'_fixed']['own']:
        return False
    return all(row['own'] > results[n]['own'] and row['total'] >= .9*results[n]['total']
               and row['dd_pct'] <= results[n]['dd_pct'] for n in bases)


def run(folder,ratesfile,paths,check=None):
    items = prepare(folder,ratesfile,paths)
    frozen = json.loads(Path(__file__).with_name('capital.json').read_text())
    output = {}
    for period in ['all',*map(str,range(2022,2027))]:
        part = {n:[r for r in records if period=='all' or
                   str(datetime.fromtimestamp(r[0]/1000,timezone.utc).year)==period]
                for n,records in items.items()}
        output[period] = {}
        for bp in (7,14):
            data,ledgers = evaluate(part,bp)
            output[period][str(bp)] = data
            if check:
                check(data,ledgers)
            if period in ('all','2026'):
                for name in NAMES:
                    ref = frozen[name][period][str(bp)]['scheduled']
                    row = data['results'][name]
                    for old,new in [('net','total'),('closed_dd_pct','dd_pct'),('without_best5','own'),('n','n')]:
                        if ref[old] != round(row[new],6):
                            raise ValueError('M19.109 mismatch')
    output['passed'] = {key:all(qualifies(output[p][bp]['results'],key)
                                 for p in ('all','2026') for bp in ('7','14'))
                        for key in ['Mix']+[n+'_'+m for n in NAMES for m in MODES]}
    return output


if __name__ == '__main__':
    print(json.dumps(run(*map(Path,sys.argv[1:])),indent=2,allow_nan=False))
