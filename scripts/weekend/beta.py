"""Frozen weekend OLS experiment #2278, returns in bp of notional."""
import csv
import math
from collections import defaultdict
from datetime import date
from itertools import product
from statistics import median


def mean(xs):
    return math.fsum(xs)/len(xs) if xs else None


def read(path):
    panels = defaultdict(list)
    with open(path, newline='') as f:
        for raw in csv.DictReader(f):
            p, m = raw['panel'], raw['market']
            if p not in ('A','B') or m not in ('NQ','ES'):
                raise ValueError('unknown panel or market')
            d = date.fromisoformat(raw['day'])
            if d.weekday()!=6 or d>date(2026,12,20) or d.year < (2025 if p=='A' else 2021):
                raise ValueError('invalid Sunday')
            r = dict(day=raw['day'])
            for k in ('btc','eth','btc_vol','eth_vol','btc_oi','eth_oi','gap','entry','exit'):
                if not raw[k].strip() and k.endswith(('_vol','_oi')):
                    r[k] = None
                else:
                    value = float(raw[k])
                    if not math.isfinite(value) or (k in ('entry','exit') and value<=0):
                        raise ValueError(f'bad {k}')
                    r[k] = value
            panels[p,m].append(r)
    for rows in panels.values():
        rows.sort(key=lambda r:r['day'])
        if len(set(r['day'] for r in rows)) != len(rows):
            raise ValueError('duplicate Sunday')
    return panels


def forecast(history, r, coin):
    """History ends before the current week, including when a half changes."""
    back = history[-26:]
    x = [v[coin] for v in back]
    y = [v['gap'] for v in back]
    slope = intercept = expected = rest = None
    if len(x)>=12:
        mx,my = mean(x),mean(y)
        var = math.fsum((i-mx)**2 for i in x)
        if var>0:
            slope = math.fsum((i-mx)*(j-my) for i,j in zip(x,y))/var
            intercept = my-slope*mx
            expected = intercept+slope*r[coin]
            rest = expected-r['gap']
    event = (rest is not None and expected*r['gap']>0 and
             abs(expected)>abs(r['gap']) and abs(rest)>=10)
    vols = [v[coin+'_vol'] for v in back[-12:]]
    base = median(vols) if len(vols)==12 and None not in vols else None
    vol,oi = r[coin+'_vol'],r[coin+'_oi']
    diff = r[coin]-r['eth' if coin=='btc' else 'btc']
    return dict(train_n=len(back),x=r[coin],gap=r['gap'],beta=slope,alpha=intercept,
                expected=expected,rest=rest,signal=event,diff=diff,
                relative=diff*rest>0 if rest is not None else None,
                rate=vol,median12=base,volume=vol>base if None not in (vol,base) else None,
                oi_change=oi,oi=oi>0 if oi is not None else None)


def trade(panel, market, entry, exit_price, side):
    raw = side*(exit_price/entry-1)*10000
    if panel=='A':
        point = {'NQ':20,'ES':50}[market]
        cost = 2*(2.5/point+.25)*10000/entry
    else:
        cost = 10*(1+exit_price/entry)+(3 if side<0 else 0)
    return dict(side=side,entry=entry,exit=exit_price,raw=raw,cost=cost,
                net=raw-cost,stress=raw-2*cost)


def summarize(trades):
    out = {}
    for kind,sign in [('all',0),('long',1),('short',-1)]:
        selected = [r for r in trades if not sign or r['side']==sign]
        out[kind+'_n'] = len(selected)
        for metric in ('raw','net','stress'):
            out[kind+'_'+metric] = mean([r[metric] for r in selected])
        out[kind+'_trim'] = mean(sorted(r['stress'] for r in selected)[:-3])
    if min(out['long_n'],out['short_n'])<10:
        out['status'] = 'too_small'
    elif min(out['long_stress'],out['short_stress'],out['all_trim'])>0:
        out['status'] = 'pass'
    else:
        out['status'] = 'failed'
    return out


def evaluate(panels):
    diagnostics, ledger, summary = [], [], []
    for p,m,c in product(('A','B'),('NQ','ES'),('btc','eth')):
        history = []
        groups = defaultdict(list)
        for r in panels.get((p,m),[]):
            year = int(r['day'][:4])
            h = 0 if year<2022 else 1 if year<(2026 if p=='A' else 2025) else 2
            key = dict(panel=p,market=m,coin=c,half=h,day=r['day'])
            v = forecast(history,r,c)
            history.append(r)
            diagnostics.append(dict(**key,**v))
            if not h or not v['signal']:
                continue
            sign = 1 if v['rest']>0 else -1
            for f in ('base','relative','volume','oi'):
                if f!='base' and not v[f]:
                    continue
                for rule,side in [('follow',sign),('reverse',-sign)]:
                    tr = dict(**key,filter=f,rule=rule,rest=v['rest'],
                              **trade(p,m,r['entry'],r['exit'],side))
                    ledger.append(tr)
                    groups[h,f,rule].append(tr)
        for f,rule in product(('base','relative','volume','oi'),('follow','reverse')):
            pair = [summarize(groups[h,f,rule]) for h in (1,2)]
            passes = all(item['status']=='pass' for item in pair)
            for h,item in enumerate(pair,1):
                summary.append(dict(panel=p,market=m,coin=c,filter=f,rule=rule,
                                    half=h,**item,passes_both=passes))
    return diagnostics,ledger,summary


def write(path,rows,empty_header=()):
    with open(path,'w',newline='') as f:
        writer = csv.DictWriter(f,fieldnames=list(rows[0]) if rows else empty_header,lineterminator='\n')
        writer.writeheader()
        for r in rows:
            writer.writerow({k:round(v,8) if isinstance(v,float) else v for k,v in r.items()})


if __name__=='__main__':
    data = read('panels.csv')
    if not data:
        raise ValueError('empty panel')
    diagnostic,ledger,summary = evaluate(data)
    write('diagnostics.csv',diagnostic)
    write('ledger.csv',ledger,'panel market coin half day filter rule rest side entry exit raw cost net stress'.split())
    write('summary.csv',summary)
