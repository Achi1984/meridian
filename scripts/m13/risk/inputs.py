"""Frozen historical inputs only. No order or network interface."""
from dataclasses import dataclass
import csv,gzip,hashlib,json
from pathlib import Path
from datetime import date,timedelta
import numpy as np

@dataclass
class Signal:
    coin: str
    day: date
    depth: float
    vol: float
    price: np.ndarray
    funding: np.ndarray
    stops: dict

def load(root):
    root=Path(root)
    for line in Path(__file__).with_name('files.sha256').read_text().splitlines():
        sha,name=line.split()
        if hashlib.sha256((root/name).read_bytes()).hexdigest()!=sha:
            raise ValueError('input changed: '+name)
    cases={}
    for i in range(2):
        with (root/'stop'/f'cases{i}.csv').open() as f:
            for r in csv.DictReader(f):
                if not r['error']:
                    cases[r['coin'],r['day']]=r
    if len(cases)!=549: raise ValueError('cohort')
    wanted=set()
    for c,d in cases:
        day=date.fromisoformat(d)
        if day+timedelta(days=5)>=date(2026,12,1): raise ValueError('cutoff')
        for k in range(-31,5):
            wanted.add((c,str(day+timedelta(days=k))))
    daily={}; payments={}
    for i in range(8):
        with (root/f'days{i}.csv').open() as f:
            for c,d,x,_,v in csv.reader(f):
                if (c,d) in wanted and float(v)>0: daily[c,date.fromisoformat(d)]=float(x)
        with (root/f'extra{i}.jsonl').open() as f:
            for c,d,_,_,_,rates in map(json.loads,f):
                if (c,d) in cases: payments[c,d]=rates
    with (root/'dyn'/'ledger.csv').open() as f:
        control={(r['coin'],r['day'],r['rule']):r for r in csv.DictReader(f) if r['rule'] in ('fixed','vol')}
    signals=[]
    for i in range(8):
        with gzip.open(root/'dyn'/f'raw{i}.gz','rt') as f:
            for c,d,bars,_,_,error in map(json.loads,f):
                r=cases.pop((c,d))
                day=date.fromisoformat(d)
                x=float(r['x'])
                a=np.asarray(bars)
                if (error or a.shape!=(7200,6) or not np.isfinite(a).all() or a[0,0]!=x
                    or (a[:,0]<=0).any() or (a[:,1]<a[:,0]).any()): raise ValueError('bars')
                p=np.r_[a[:,0],float(r['y'])]/x
                prior=np.array([daily[c,day-timedelta(days=k)] for k in range(15,0,-1)])
                vol=float(np.clip(2*np.std(prior[1:]/prior[:-1]-1,ddof=1),.08,.30))
                rates=[row for row in payments[c,d] if 0<=row[0]<=120]
                if rates[0][0]!=0 or rates[-1][0]!=120: raise ValueError('funding bounds')
                paid=np.zeros(7201)
                for prev,(h,gap,rate,mark) in zip(rates,rates[1:]):
                    if gap not in (1,2,4,8) or h-prev[0]!=gap or not mark or mark<=0: raise ValueError('settlement')
                    paid[60*h]=rate*mark/x
                paid=paid.cumsum()
                if not np.isfinite(paid).all() or abs(paid[-1]*100-float(r['total']))>1e-7: raise ValueError('funding')
                stops={}
                for rule,dist in [('fixed',.10),('vol',vol)]:
                    hit=np.flatnonzero(a[:,1]>=x*(1+dist)*(1-1e-13))
                    t=int(hit[0])+1 if len(hit) else 7200
                    fill=max(1+dist,p[t-1],p[t]) if len(hit) else p[t]
                    stops[rule]=(t,fill,'stop' if len(hit) else 'time')
                    ref=control[c,d,rule]
                    if t!=int(ref['t']) or abs(100*(1-fill+paid[t]-.001*(1+fill))-float(ref['net']))>1e-6:
                        raise ValueError('reference mismatch')
                signals.append(Signal(c,day,float(r['depth'] or 0),vol,p,paid,stops))
    if cases: raise ValueError('missing source')
    return sorted(signals,key=lambda s:(s.day,s.coin)),daily
