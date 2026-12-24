"""M15.41–45 offline, #2489."""
import sys,json
from decimal import Decimal
from pathlib import Path
import pandas as pd
import numpy as np
from check1545.reference import notional
sys.path.insert(0,'../m1540')
from run40 import prepare,inputs,save
from run10 import archive
from match40 import exact
import sizing

Q=900000
H=4*Q

def value(event):
    ts,rx,side,q,p=event
    v=0.
    if side=='BUY' and q and p and float(q)>0 and float(p)>0:
        v=float(Decimal(str(q))*Decimal(str(p)))
    assert np.isclose(v,notional(side,q,p),rtol=1e-12)
    return v

def flow(data,c,t,i):
    a=data.get((c,t+i*H))
    if not isinstance(a,list):return None
    return sum(value(x) for x in a if t-3*H<=x[0]<t and x[1]<t*1000000)

def volumes(data,c,t):
    pairs=[]
    for i in (-3,-2,-1):
        a,b=flow(data,c,t,i),flow(data,c,t-3*H,i)
        if a is not None and b is not None:pairs.append((a,b))
    out=dict(coin=c,hours=len(pairs))
    if pairs:
        a,b=map(sum,zip(*pairs))
        out.update(warn=a,control=b,delta_hour=(a-b)/len(pairs))
    return out

def move(closes,t):
    end=t//Q*Q-Q
    if end not in closes or end-3*H not in closes:return np.nan
    return float(closes[end])/float(closes[end-3*H])-1

def signal(prices,oi,rates,day,cut):
    end=cut//Q*Q
    if cut<day+4*H:return None
    change=move({k:r[1] for k,r in prices.items()},cut)
    f=[rate for minute,delay,rate,_ in rates if day+minute*60000+delay<=cut]
    try:
        now=oi[end-Q]
        old=oi[end-Q-3*H]
        bars=[prices[end-i*Q] for i in (1,2,3,4)]
        share=sum(float(r[3]) for r in bars)/sum(float(r[2]) for r in bars)
    except (KeyError,ZeroDivisionError):return None
    if not f or min(now,old)<=0 or not np.isfinite([now,old,change,share,f[-1]]).all():return None
    warn=change>=.05-1e-12 and now<old and f[-1]<=0
    return dict(change=change,oi=now/old-1,funding=f[-1],share=share,price=change>=.05-1e-12,
                warn=warn,aggressive=warn and share>.5)

def load(folder):
    prices,oi,by,data={},{},{},{}
    for i in range(4):
        for row in map(json.loads,(folder/f'part{i}.jsonl').read_text().splitlines()):
            src,c,d,a=row[:4]
            if src=='hft':
                data[c,pd.Timestamp(d).value//10**6]=a
            else:
                prices[c]={int(k):v for k,v in a.items()}
                oi[c]={pd.Timestamp(k).value//10**6:float(v) for k,v in row[4].items() if v}
                assert max(prices[c])<pd.Timestamp('2026-12-01').value//10**6
    for c,b,states in map(json.loads,(folder/'part4.jsonl').read_text().splitlines()):
        by[c]={int(k):v for k,v in b.items()}
    assert len(prices)==112 and len(data)==54 and len(by)==21
    return prices,oi,by,data

def test_events(folder,raw):
    prices,oi,by,data=load(folder)
    source=archive(raw)
    vols,events,venues=[],[],[]
    for c,d,h in pd.read_csv('jobs.csv').itertuples(index=False,name=None):
        day=pd.Timestamp(d).value//10**6
        t=day+h*H
        venues.append(dict(coin=c,day=d,h=h,binance=move({k:v[1] for k,v in prices[c].items()},t),bybit=move(by[c],t)))
        if (c,t) not in data:continue
        vols.append(volumes(data,c,t))
        for hour in range(t-6*H,t+3*H,H):
            rows=data[c,hour]
            if not isinstance(rows,list):continue
            for a in range(hour,hour+H,Q):
                first=min((x[0] for x in rows if a<=x[0]<a+Q and value(x)>0),default=None)
                for lead in (15,30,60):
                    cut=(first if first is not None else a)-lead*60000
                    s=signal(prices[c],oi[c],source[c]['rates'],day,cut)
                    if s is None:continue
                    events.append(dict(coin=c,bin_ms=a,first_ms=first,event=first is not None,
                        lead=lead,cut_ms=cut,**s))
    v=pd.DataFrame(vols)
    save(v,'volume')
    print(v,exact(v.delta_hour.dropna()))
    e=pd.DataFrame(events)
    save(e,'events')
    save(e.groupby(['lead','event']).agg(n=('coin','size'),coins=('coin','nunique'),
         price=('price','sum'),warn=('warn','sum'),aggressive=('aggressive','sum')).reset_index(),'leads')
    save(pd.DataFrame(venues),'venues')
    return prices

if __name__=='__main__':
    root,book,metrics,folder=map(Path,sys.argv[1:])
    prices=test_events(folder,book)
    rows=inputs(root,book,metrics)
    prepare(rows)
    sizing.run(rows,prices)
