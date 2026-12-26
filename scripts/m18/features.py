"""Frozen #2544 inputs from local M13.44 archives, dated UTC."""
from pathlib import Path
from datetime import datetime
from zoneinfo import ZoneInfo
import sys
import pandas as pd
import numpy as np
from functools import lru_cache

def guard():
    if datetime.now(ZoneInfo("Europe/Vienna")).year >= 2027:
        raise SystemExit("closed")

def gates(q):
    return ((q.B>.5)&(q.E>q.C)&(q.R>0),
            (q.B<.5)&(q.E<q.C)&(q.R<0),
            (q.V>1)&(q.C*q.E<0))

def market(x,v,exclude):
    # Every input through D-1 00 UTC. V uses D-2, median D-22..D-3.
    r=v.where(v>0).rolling(7).sum().shift(2).drop(columns=[c for c in x if c[:-4] in exclude])
    basket=r.rank(axis=1,ascending=False,method='first')<=200
    lag=x.shift(1)/x.shift(2)-1
    alt=lag.where(basket.reindex(columns=x.columns,fill_value=False))
    vr=v.shift(2)/v.shift(3).rolling(20).median()
    def share(k):
        a=v.shift(k).where(basket).sum(axis=1,min_count=1)
        return a/(a+v.BTCUSDT.shift(k)+v.ETHUSDT.shift(k))
    m=pd.DataFrame(dict(B=alt.gt(0).sum(axis=1)/alt.count(axis=1),
        V=vr.where(basket).median(axis=1),R=share(2)-share(3),
        C=lag.BTCUSDT,E=lag.ETHUSDT,basket_n=basket.sum(axis=1),
        breadth_n=alt.count(axis=1),volume_n=vr.where(basket).count(axis=1)))
    m['long'],m['short'],m['pause']=gates(m)
    return m

@lru_cache(40)
def funding(c,m):
    guard()
    file=Path('cache')/f'{c}-{m}.npz'
    if not file.exists():return np.empty((0,4))
    with np.load(file) as arch:return arch['r']

def last(c,day):
    guard()
    cutoff=day-pd.Timedelta(days=1)
    t=int(cutoff.timestamp()/60)
    for m in sorted(set([str(cutoff)[:7],str(cutoff-pd.Timedelta(hours=8))[:7]]),reverse=True):
        a=funding(c,m)
        rows=a[(a[:,0]<=t)&(a[:,0]>=t-480)]
        if len(rows):return rows[-1,2],int(t-rows[-1,0])
    return np.nan,np.nan

if __name__=='__main__':
    guard()
    sys.path.insert(0,'src')
    from select30 import EXCLUDED
    ds=[]
    for i in range(8):
        guard()
        ds.append(pd.read_csv(f'src/days{i}.csv',names=['c','day','o','z','v']))
    d=pd.concat(ds)
    d=d[(d.day!='missing')&d.c.str.endswith('USDT')].drop_duplicates()
    d.day=pd.to_datetime(d.day)
    assert d.day.max()<pd.Timestamp('2026-12-01')
    d=d.set_index(['day','c']).astype(float)
    x=d.o.unstack().reindex(pd.date_range('2021-09-01','2026-11-30'))
    m=market(x,d.v.unstack().reindex_like(x),EXCLUDED).loc['2021-12-01':'2026-11-24']
    m.to_csv('market.csv',index_label='day')
    guard()
    y=pd.read_pickle('full').query('h==120').sort_values(['c','day'])
    q=y[['id','c','day','band','phase','block','S','S2','L','L2','gone','gap']].join(m,on='day').copy()
    assert len(q)==15127 and q.id.is_unique and q[['B','V','R','C','E']].notna().all().all()
    q[['F','age']]=[last(r.c,r.day) for r in q.itertuples()]
    q.sort_values('id').to_csv('events18.csv',index=False)
    q[['id','long','short','pause']].astype(int).to_csv('flags',sep=' ',index=False,header=False)
    print(q[['B','V','R','C','E','F','age','basket_n','volume_n']].describe())
