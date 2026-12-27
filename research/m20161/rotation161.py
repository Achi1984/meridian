"""Fixed protocol #2960. No parameter selection or changes to trading."""
from collections import defaultdict
import csv, math, sys
from random import Random
from pathlib import Path
from statistics import mean, median
from hashlib import sha256
from itertools import groupby
from attribution146 import PINS
from engine import day, save
from trades81 import rounded
import replay, risk51

YEARS=(2024,2025,2026)
MONTHS=tuple(range(2,12))


def eligible(d):
    return d.year in YEARS and d.month in MONTHS and (d.month,d.day)!=(2,29)


def describe(v):
    if len(v)!=96 or not all(map(math.isfinite,v)):
        raise ValueError('incomplete path')
    peak=max(v)
    run=max((len(list(g)) for positive,g in groupby(v,key=lambda x:x>0) if positive),default=0)
    return peak,15*(1+v.index(peak)),run*15,v[-1]


def sample(root,prev,btc,bp):
    raw=(prev/f'fixed_OKX_{bp}.csv').read_bytes()
    if sha256(raw).hexdigest()!=PINS['OKX',bp]:
        raise ValueError('wrong journal')
    for x in csv.DictReader(raw.decode().splitlines()):
        t,end=int(x['entry']),int(x['exit'])
        d=day(t)
        if x['sleeve']!='long' or not eligible(d):
            continue
        if t%risk51.Q or end-t!=risk51.DAY:
            raise ValueError('grid')
        s=x['symbol']
        p,r=risk51.path(root,'OKX',s,t,end)
        marks=list(risk51.mark(p,r,t,end,100,bp))
        path=[v for ts,v,_,_ in marks if ts>t]
        _,_,cost,funding=marks[-1]
        peak,delay,run,net=describe(path)
        if abs(net-100*float(x['pnl'])/float(x['size']))>1e-6:
            raise ValueError('net')
        yield dict(year=d.year,month=d.month,date=d.day,symbol=s,entry=t,
                   phase='below' if replay.weight(replay.btc_window(btc,t))<1 else 'above_or_equal',
                   gross=100*(p[end]/p[t]-1),cost=cost,funding=funding,peak=peak,delay=delay,run=run,net=net,path=path)


def avg(g):
    return mean(x['net'] for x in g)


def stats(g):
    v=[x['net'] for x in g]
    a=[x for x in v if x>0]
    b=[x for x in v if x<0]
    rec=dict(n=len(g),hit_pct=100*len(a)/len(g),avg_win=mean(a) if a else None,
             avg_loss=mean(b) if b else None,total=math.fsum(v),zero_months=10-len({x['month'] for x in g}))
    for k in ('net','peak','delay','run'):
        vals=[x[k] for x in g]
        rec[k+'_mean']=mean(vals)
        rec[k+'_median']=median(vals)
    return rec


def matched(groups,key):
    common=set.intersection(*({x[key] for x in g} for g in groups))
    if not common:
        raise ValueError('no common strata')
    for g in groups:
        parts={k:[x for x in g if x[key]==k] for k in sorted(common)}
        yield dict(strata='|'.join(parts),counts='|'.join(str(len(v)) for v in parts.values()),
                   covered=sum(map(len,parts.values())),n=len(g),equal_mean=mean(avg(v) for v in parts.values()))


def effect(a,b):
    return (len(b)-len(a))*(avg(b)+avg(a))/2,(avg(b)-avg(a))*(len(b)+len(a))/2


def quantile(sorted_values,p):
    k=(len(sorted_values)-1)*p
    i=int(k)
    return sorted_values[i]+(k-i)*(sorted_values[math.ceil(k)]-sorted_values[i])


def contrast(a,b,draws):
    def cells(g):
        return {m:(sum(x['net'] for x in g if x['month']==m),sum(x['month']==m for x in g)) for m in MONTHS}
    left,right=map(cells,(a,b))
    def calc(c,months):
        n=sum(c[m][1] for m in months)
        return sum(c[m][0] for m in months)/n if n else None
    diff=[]
    for months in draws:
        lo,hi=calc(left,months),calc(right,months)
        if lo is not None and hi is not None:
            diff.append(hi-lo)
    diff.sort()
    omit=[]
    for k,levels in [('month',MONTHS),('symbol',sorted({x['symbol'] for x in a+b}))]:
        for level in levels:
            aa,bb=([x for x in g if x[k]!=level] for g in (a,b))
            omit.append(dict(field=k,excluded=str(level),delta=avg(bb)-avg(aa)))
    trimmed=[avg([x for x in g if (x['month'],x['date'])!=(11,30)]) for g in (a,b)]
    low,high=quantile(diff,.025),quantile(diff,.975)
    freq,unit=effect(a,b)
    worst=max(x['delta'] for x in omit)
    return dict(delta_sum=freq+unit,frequency=freq,per_trade=unit,delta_mean=avg(b)-avg(a),
                valid=len(diff),low=low,high=high,max_omission=worst,
                without_nov30=trimmed[1]-trimmed[0],passes=high<0 and worst<0),omit


def run(root,prev,prices,out):
    btc=replay.load_btc(prices)
    rng=Random(20161)
    draws=[rng.choices(MONTHS,k=10) for _ in range(10000)]
    tables=defaultdict(list)
    for bp in (7,14):
        rows=list(sample(root,prev,btc,bp))
        groups=[[x for x in rows if x['year']==y] for y in YEARS]
        for y,g in zip(YEARS,groups):
            for m in MONTHS:
                part=[x for x in g if x['month']==m]
                tables['months162'].append(dict(bp=bp,year=y,month=m,n=len(part),
                    **{k:math.fsum(x[k] for x in part) for k in ('gross','cost','funding','net')}))
            tables['annual161'].append(dict(bp=bp,year=y,**stats(g)))
        for key in ('symbol','phase'):
            for y,r in zip(YEARS,matched(groups,key)):
                tables['matched163'].append(dict(bp=bp,year=y,field=key,**r))
        for y,g in zip(YEARS[1:],groups[1:]):
            result,omit=contrast(groups[0],g,draws)
            tables['change176'].append(dict(bp=bp,year=y,**result))
            tables['omit178'].extend(dict(bp=bp,year=y,**r) for r in omit)
    for name,rows in tables.items():
        save(out/(name+'.csv'),rounded(rows))


if __name__=='__main__':
    run(*map(Path,sys.argv[1:]))
