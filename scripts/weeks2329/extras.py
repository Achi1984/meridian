"""Exact funding, with missing or ambiguous intervals kept out of net results."""
import json
import numpy as np
import pandas as pd

def settle(rates,start):
    events=[v for v in rates if 0<=v[0]<=120]
    if not events or events[0][0]!=0 or events[-1][0]!=120:
        return None
    paid=0
    for (prev,*_), (h,interval,r,mark) in zip(events,events[1:]):
        if not mark or mark<=0 or h-prev!=interval or interval not in (1,2,4,8):
            return None
        paid+=100*r*mark/start
    return paid

def enrich(e,daily):
    rows=[]
    for i in range(8):
        with open(f'extra{i}.jsonl') as f:
            for c,d,o1,o2,depth,rates in map(json.loads,f):
                day=pd.Timestamp(d).date()
                assert d<'2026-12'
                a=daily[c]
                before=[r for h,interval,r,mark in rates if -24<=h<0]
                rows.append(dict(coin=c,day=d,oi=100*(o2/o1-1) if o1 and o2 else None,
                            depth=depth,fundingBP=before[-1]*10000 if before else None,
                            paid=settle(rates,a[day][0]) if day in a else None))
    v=e.drop(columns=['oi','fundingBP']).merge(pd.DataFrame(rows),on=['coin','day'],validate='one_to_one')
    assert len(v)==len(e)==len(rows)
    v['longRaw']=v.long
    v['shortRaw']=v.short
    v['long']-=v.paid
    v['short']+=v.paid
    return v

def profiles(e):
    rows=[]
    for age,a in e.groupby('age'):
        for side in ['long','short']:
            for label,t in [('win',a[a[side]>0]),('loss',a[a[side]<0])]:
                r=dict(age=age,side=side,group=label,n=len(t))
                for k in ['volM','oi','fundingBP','depth','amihud','btc']:
                    q=t[k].dropna()
                    r[k+'N']=len(q)
                    r[k]=q.median() if len(q) else None
                rows.append(r)
    return pd.DataFrame(rows)
