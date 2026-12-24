"""M15.37. Compare the same offsets of windows with readable archives."""
import pandas as pd
import json
from itertools import product
from check1540.reference import sign_p

def count(data,c,t,i):
    a=t+pd.Timedelta(hours=i)
    rows=data.get((c,a))
    if not isinstance(rows,list):return None
    return sum(side=='BUY' and t.value-10800000000000<=event*1000000<t.value
               and received<t.value for event,received,side in rows)

def pair(data,c,t,lag):
    u=t-pd.Timedelta(hours=lag)
    pairs=[]
    for i in (-3,-2,-1):
        a,b=count(data,c,t,i),count(data,c,u,i)
        if a is not None and b is not None:pairs.append((a,b))
    out=dict(coin=c,utc=str(t),lag=lag,hours=len(pairs))
    if pairs:
        a,b=map(sum,zip(*pairs))
        out.update(warn=a,control=b,delta=(a-b)/len(pairs))
    return out

def exact(values):
    v=[x for x in values if x!=0]
    if not v:return None
    return sum(abs(sum(s))>=abs(sum(1 if x>0 else -1 for x in v))
               for s in product([-1,1],repeat=len(v)))/2**len(v)

def audit(before,controls):
    data={}
    for folder in (before,controls):
        for src,c,date,rows in map(json.loads,(folder/'liq0.jsonl').read_text().splitlines()):
            if src!='hft':continue
            k=(c,pd.Timestamp(date))
            assert k not in data and k[1].year<2027
            data[k]=rows
    log=pd.DataFrame([dict(coin=c,utc=str(t),status='read' if isinstance(v,list) else v)
                      for (c,t),v in data.items()])
    log.to_csv('coverage.csv',index=False)
    obs=[]
    for c,d,h in pd.read_csv('jobs.csv').itertuples(index=False,name=None):
        t=pd.Timestamp(d,tz='UTC')+pd.Timedelta(hours=h)
        if t<pd.Timestamp('2025-06-28',tz='UTC'):continue
        for lag in (3,24,48):obs.append(pair(data,c,t,lag))
    z=pd.DataFrame(obs)
    assert len(z)==18
    z.to_csv('pairs.csv',index=False)
    out=[]
    for lag,x in z.groupby('lag'):
        for minimum in [1,3]:
            a=x[x.hours>=minimum]
            d=a.delta.tolist()
            assert exact(d)==sign_p(d)
            out.append(dict(lag=lag,min_hours=minimum,n=len(d),hours=a.hours.sum(),
                warn=a.warn.sum(),control=a.control.sum(),positive=sum(i>0 for i in d),
                negative=sum(i<0 for i in d),median=a.delta.median(),p=exact(d)))
    pd.DataFrame(out).to_csv('matched.csv',index=False)
