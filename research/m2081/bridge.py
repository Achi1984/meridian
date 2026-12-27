"""M20.86–89. Offline accounting bridge and calendar-week block bootstrap."""
from collections import defaultdict
from datetime import datetime, date, timezone
from itertools import permutations
from math import fsum, isclose, isfinite
from pathlib import Path
from statistics import mean, quantiles
from random import Random
from hashlib import sha256
import csv
import sys

DIGEST = 'fe6f51a88fa10d3c5017a8bff12fd156d81bd492ca845b84946d15ff9e655e94'
WINDOWS = {'early': (date(2022,1,29),date(2023,12,31)), 'OKX': (date(2024,1,29),date(2026,11,30))}
FACTORS = ('days','entries_per_day','hit_rate','mean_win','mean_nonwin')
REPEATS = 10000
SEED = 2081


def utc(ms):
    return datetime.fromtimestamp(ms/1000,timezone.utc).date()


def monday(d):
    return d.toordinal()-d.weekday()


def consolidate(rows,era):
    start,end=WINDOWS[era]
    trades=defaultdict(list)
    weeks={i:0. for i in range(monday(start),monday(end)+1,7)}
    used=set()
    for r in rows:
        t,e=int(r['entry']),int(r['exit'])
        x,p=float(r['size']),float(r['pnl'])
        key=(t,r['symbol'],r['sleeve'])
        if not (start<=utc(t)<=utc(e)<=end and t<e and 0<x<float('inf') and isfinite(p)):
            raise ValueError('invalid execution')
        if (key,e) in used:
            raise ValueError('duplicate exit')
        used.add((key,e))
        trades[key].append((x,p))
        weeks[monday(utc(e))]+=p
    merged=[(fsum(x for x,p in v),fsum(p for x,p in v)) for v in trades.values()]
    if not isclose(fsum(weeks.values()),fsum(p for x,p in merged),abs_tol=1e-8):
        raise ValueError('unreconciled')
    return merged,list(weeks.values()),(end-start).days+1


def factors(values,days):
    win=[x for x in values if x>0]
    nonwin=[x for x in values if x<=0]
    if not win or not nonwin:
        raise ValueError('both outcomes needed')
    return days,len(values)/days,len(win)/len(values),mean(win),mean(nonwin)


def result(v):
    days,rate,hit,gain,loss=v
    return days*rate*(hit*gain+(1-hit)*loss)


def bridge(left,right):
    """Average marginal contributions over the 120 possible orderings."""
    effects=[[] for x in FACTORS]
    for order in permutations(range(len(FACTORS))):
        v=list(left)
        for i in order:
            previous=result(v)
            v[i]=right[i]
            effects[i].append(result(v)-previous)
    out=[mean(v) for v in effects]
    if not isclose(fsum(out),result(right)-result(left),abs_tol=1e-8):
        raise ValueError('decomposition')
    return out


def stress(values):
    return fsum(values)-fsum(sorted((v for v in values if v>0),reverse=True)[:5])


def bootstrap(early,late):
    """Draw the original number of calendar weeks with replacement within each era."""
    rng=Random(SEED)
    def draw(series):
        return fsum(rng.choices(series,k=len(series)))/len(series)
    values=[]
    for _ in range(REPEATS):
        a,b=draw(early),draw(late)
        values.append((a,b,b-a))
    for sample in zip(*values):
        q=quantiles(sample,n=40,method='inclusive')
        yield q[0],q[-1]


def write(folder,name,rows):
    with (folder/name).open('w',newline='') as f:
        w=csv.DictWriter(f,fieldnames=rows[0],lineterminator='\n')
        w.writeheader()
        for row in rows:
            w.writerow({k:round(v,8) if isinstance(v,float) else v for k,v in row.items()})


def run(source,folder):
    raw=Path(source).read_bytes()
    if sha256(raw).hexdigest()!=DIGEST:
        raise ValueError('unverified baseline')
    rows=[r for r in csv.DictReader(raw.decode().splitlines()) if r['base']=='183_half']
    stats,changes,uncertainty=[],[],[]
    for bp in ('7','14'):
        for leg in ('both','algo','long'):
            weeks=[]
            inputs=defaultdict(list)
            for era in WINDOWS:
                selected=[r for r in rows if r['era']==era and r['bp']==bp and leg in ('both',r['sleeve'])]
                trades,w,days=consolidate(selected,era)
                weeks.append(w)
                for unit,values in [('actual',[p for size,p in trades]),
                                    ('per100',[100*p/size for size,p in trades])]:
                    v=factors(values,days)
                    inputs[unit].append(v)
                    stats.append(dict(bp=bp,leg=leg,era=era,unit=unit,entries=len(values),
                                      **dict(zip(FACTORS,v)),net=fsum(values),avg=mean(values),
                                      ex5trades=stress(values),ex5weeks=stress(w) if unit=='actual' else ''))
            for unit,(left,right) in inputs.items():
                changes.append(dict(bp=bp,leg=leg,unit=unit,delta=result(right)-result(left),
                                    **dict(zip(FACTORS,bridge(left,right)))))
            a,b=map(mean,weeks)
            for label,point,(lo,hi) in zip(('early','OKX','late_minus_early'),(a,b,b-a),bootstrap(*weeks)):
                uncertainty.append(dict(bp=bp,leg=leg,era=label,early_weeks=len(weeks[0]),
                                        late_weeks=len(weeks[1]),mean_week=point,p025=lo,p975=hi))
    write(folder,'bridge_stats.csv',stats)
    write(folder,'bridge_effects.csv',changes)
    write(folder,'bridge_weeks.csv',uncertainty)


if __name__=='__main__':
    run(sys.argv[1],Path(sys.argv[2]))
