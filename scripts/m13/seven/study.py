"""Frozen offline test #2366. Run from seven/."""
from pathlib import Path
from datetime import date,timedelta
from types import SimpleNamespace
import csv, json, gzip, hashlib, sys
import numpy as np
import pandas as pd
from book import simulate
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'registry'))
from register import weekly,test_matrix,EVENT,holm
from skeptic.reference import first_trigger

MODES=('base','squeeze','volume','oi','funding','all','tight','wide')


def trigger(bars):
    v=np.r_[0.,bars[:,4].cumsum()]
    recent=v[60:]-v[45:-15]
    prior=v[45:-15]-v[30:-30]
    match=np.flatnonzero((bars[59:,3]/bars[:-59,0]>=1.05)&(prior>0)&(recent>=2*prior))
    return int(match[0]+60) if len(match) else None


def signal(r,mode):
    tests=dict(volume=r.volM>=10,oi=r.oi<=0,funding=r.fundingBP>=0)
    if not tests.get(mode,all(tests.values()) if mode=='all' else True):
        return None
    dist=dict(tight=.05,wide=.15).get(mode,.1)
    t=7200
    why='time'
    hit=np.flatnonzero(r.high>=(1+dist)*(1-1e-13))
    if len(hit):
        t=int(hit[0]+1)
        why='stop'
    if mode=='squeeze' and r.alarm and r.alarm<t:
        t,why=r.alarm,'squeeze'
    fill=max(1+dist,r.price[t-1],r.price[t]) if why=='stop' else r.price[t]
    return SimpleNamespace(coin=r.coin,day=r.day,side=-1,vol=dist,price=r.price,
                           funding=r.carry,stop=(t,fill,why))


def inputs():
    if hashlib.sha256((ROOT/'events2329.csv').read_bytes()).hexdigest()!=EVENT:
        raise ValueError('events')
    df=pd.read_csv(ROOT/'events2329.csv').query("age==7 and phase=='flat'").dropna(subset=['short'])
    keys={(r.coin,r.day):r for r in df.itertuples()}
    if len(keys)!=185:
        raise ValueError('universe')
    for path,base,limit in [(ROOT/'risk/files.sha256',ROOT,16),(Path('raw.sha256'),Path('.'),8)]:
        for line in path.read_text().splitlines()[:limit]:
            digest,file=line.split()
            if hashlib.sha256((base/file).read_bytes()).hexdigest()!=digest:
                raise ValueError(file)
    required=set(keys)|{(c,str(date.fromisoformat(d)+timedelta(days=5))) for c,d in keys}
    daily={}
    funding={}
    for i in range(8):
        with open(ROOT/f'days{i}.csv') as f:
            for c,d,x,*_ in csv.reader(f):
                if (c,d) in required:
                    daily[c,d]=float(x)
        with open(ROOT/f'extra{i}.jsonl') as f:
            for c,d,*_,events in map(json.loads,f):
                if (c,d) in keys:
                    funding[c,d]=events
    data=[]
    missing=[]
    for i in range(8):
        with gzip.open(f'raw{i}.gz','rt') as f:
            for c,d,bars,_,_,err in map(json.loads,f):
                key=c,d
                row=keys.pop(key)
                if err or len(bars)!=7200:
                    missing.append(key)
                    continue
                a=np.asarray(bars)
                x=daily[key]
                day=date.fromisoformat(d)
                if a[0,0]!=x or not np.isfinite(a).all() or a[:,:4].min()<=0 or a[:,4].min()<0:
                    raise ValueError(key)
                price=np.r_[a[:,0],daily[c,str(day+timedelta(days=5))]]/x
                carry=np.zeros(7201)
                for h,interval,rate,mark in funding[key]:
                    if 0<h<=120:
                        carry[h*60]=rate*mark/x
                carry=carry.cumsum()
                if abs(100*(1-price[-1]+carry[-1]-.001*(1+price[-1]))-row.short)>1e-6:
                    raise ValueError(key)
                if trigger(a)!=first_trigger(bars):
                    raise ValueError(('Claude reference mismatch',key))
                data.append(SimpleNamespace(coin=c,day=day,price=price,high=a[:,1]/x,carry=carry,
                    volM=row.volM,oi=row.oi,fundingBP=row.fundingBP,alarm=trigger(a)))
    if keys:
        raise ValueError('archive incomplete')
    pd.DataFrame(missing,columns=['coin','day']).to_csv('missing.csv',index=False)
    return data


def run():
    data=inputs()
    rows=[]
    fills=[]
    vectors=[]
    for mode in MODES:
        signals=[s for r in data if (s:=signal(r,mode))]
        for bp in (10,20):
            stats,ledger=simulate(signals,bp)
            for x in ledger:
                fills.append(dict(mode=mode,bp=bp,**x))
            f=pd.DataFrame(ledger)
            if bp==10:
                vectors.append(weekly(f.day,f.net))
            cut=date(2024,1,1)
            rows.append(dict(mode=mode,bp=bp,usable=len(data),eligible=len(signals),
                      **stats,early=f.net[f.day<cut-timedelta(days=5)].sum(),late=f.net[f.day>=cut].sum(),
                      fees=f.fees.sum(),funding=f.funding.sum(),alarms=(f.reason=='squeeze').sum()))
    t,p=test_matrix(np.column_stack(vectors))
    old=pd.read_csv(ROOT/'registry/registry.csv')
    if len(old)!=85:
        raise ValueError('unexpected prior family')
    adj=holm(np.r_[old.p,p])
    family=pd.concat([old[['id','p']],pd.DataFrame(dict(id=['seven-'+m for m in MODES],p=p))],ignore_index=True)
    family['holm93']=adj
    family.to_csv('family.csv',index=False,float_format='%.9f')
    for j,(a,b) in enumerate(zip(rows[::2],rows[1::2])):
        a.update(t=t[j],p=p[j],holm93=adj[85+j],bonf=min(1.,93*p[j]),passes=bool(len(data)==185 and t[j]>3 and 93*p[j]<=.05
                 and b['ex5']>0 and all(r['n']>=100 and min(r['early'],r['late'])>0 and r['dd_pct']<15 and
                 not r['liquidations'] and not r['halted'] for r in (a,b))))
    pd.DataFrame(rows).to_csv('results.csv',index=False,float_format='%.9f')
    pd.DataFrame(fills).to_csv('fills.csv',index=False,float_format='%.11f')


if __name__=='__main__':
    run()
