"""M15.01–05. Run offline from scripts/m1505."""
import sys,json,math,csv
from pathlib import Path
from types import SimpleNamespace
import pandas as pd
import numpy as np
sys.path.insert(0,'../m1495')
from run95 import prepare,account,route,START,END
from check1505.reference import sell

def decode(r,x):
    time=pd.Timestamp(r.day)
    if not START<=time or time+pd.Timedelta(days=5)>=END:
        raise ValueError('scope')
    if x['errors'] or len(x['bars'])!=120:
        return None,'archive'
    a=np.array(x['bars'])
    if a.shape!=(120,4) or not np.isfinite(a).all() or a.min()<=0 or (a.max(axis=1)!=a[:,1]).any() or (a.min(axis=1)!=a[:,2]).any() or not x['exit']>0:
        return None,'prices'
    f=np.zeros(121)
    rates=x['rates']
    if not rates or rates[0][0]!=0 or rates[-1][0]!=7200:
        return None,'funding'
    prev=-1
    for i,offset,rate,px in rates:
        if i%60 or (prev>=0 and i-prev not in (60,120,240,360,480)) or not 0<=offset<60000 or not np.isfinite(rate*px) or px<=0:
            return None,'funding'
        prev=i
        # A delayed rate enters the next hourly decision. Never apply after expiry.
        h=i//60+int(offset>0)
        if 0<h<=120:
            f[h]+=rate*px/a[0,0]
    v=SimpleNamespace(coin=r.coin,day=r.day,entry=a[0,0],exit=x['exit'],age=30,volume=x['volume'])
    return (v,a,f.cumsum(),0.,(time-START).days*24),'ok'

def book(x):
    if not x['book'] or not x.get('factor'):
        return {}
    delay,bids,ask=x['book']
    if not 0<=delay<=60000 or not bids:
        return {}
    levels=[(float(p),float(v)*x['factor']) for p,v,*_ in bids]
    bid=levels[0][0]
    if not 0<bid<float(ask[0]) or levels!=sorted(levels,reverse=True):
        return {}
    quantity=250/bid
    left=quantity
    value=0.
    for i,(p,v) in enumerate(levels,1):
        used=min(left,v)
        left-=used
        value+=used*p
        if left<=1e-12:break
    check=sell(levels,quantity)
    out=dict(delay_ms=delay,bid=bid,spread_bp=2e4*(float(ask[0])-bid)/(float(ask[0])+bid),factor=x['factor'])
    if left>1e-12:
        assert check is None
        return out
    avg=value/quantity
    np.testing.assert_allclose(avg,check,rtol=1e-10,atol=0)
    out.update(levels=i,impact_bp=1e4*(1-avg/bid),vwap=avg)
    return out

def event(row):
    r,a,f,_,_=row
    return 250*route(r,a,f,'fixed',7,0)[1][-1]

def main(root,late,hour,archives):
    bn={r.coin:(r,a,f,s,h) for r,a,f,s,h in prepare(root,late,hour) if r.age==30}
    raw={}
    for i in range(8):
        with (archives/f'ok{i}.jsonl').open() as fp:
            for x in map(json.loads,fp):
                if x['coin'] in raw:raise ValueError('duplicate')
                raw[x['coin']]=x
    jobs=pd.read_csv('jobs.csv')
    if set(raw)!=set(jobs.coin):raise ValueError('manifest')
    pairs=[]
    books=[]
    ok={}
    for r in jobs.itertuples():
        x=raw[r.coin]
        y,status=decode(r,x)
        z=bn[r.coin]
        assert z[0].day==r.binance
        delta=(pd.Timestamp(r.day)-pd.Timestamp(r.binance)).days
        p=dict(coin=r.coin,confirmed=r.official,ok_day=r.day,bn_day=r.binance,lag=delta,status=status,volume_proxy=x.get('quote_proxy',False),delayed=any(q[1]>0 for q in x['rates']))
        if y:
            ok[r.coin]=y
            p.update(ok_open=y[0].entry,bn_open=z[0].entry,ok_net=event(y),bn_net=event(z),
                     simultaneous_bp=1e4*(y[0].entry/z[0].entry-1) if not delta else None)
        pairs.append(p)
        if r.official:books.append(dict(coin=r.coin,day=r.day,**book(x)))
    df=pd.DataFrame(pairs)
    df.to_csv('pairs.csv',index=False,float_format='%.10f')
    pd.DataFrame(books).to_csv('depth.csv',index=False,float_format='%.10f')
    print(df.groupby(['confirmed','status']).size())
    ranks=[]
    stats=[]
    for group,q in [('confirmed',df[df.confirmed==1]),('broad',df),('same',df[df.lag==0]),('strict',df[(df.confirmed==1)&(~df.volume_proxy)&(~df.delayed)]),('confirmed_same',df[(df.confirmed==1)&(df.lag==0)])]:
        coins=q[q.status=='ok'].coin
        if not len(coins):continue
        for venue,data in [('OKX',ok),('Binance',bn)]:
            rows=sorted([data[c] for c in coins],key=lambda v:(v[0].day,-v[0].volume,v[0].coin))
            for omit in (False,True):
                for bp,slip in [(7,0),(14,0),(14,50)]:
                    if not any(not omit or not r.day.startswith('2025') for r,*_ in rows):continue
                    z,m=account(rows,'fixed',bp,slip,omit)
                    if venue=='OKX':
                        for high in (False,True):
                            def priority(v):
                                r=v[0]
                                return r.day,(-1e30 if high else 0) if raw[r.coin].get('quote_proxy') else -r.volume,r.coin
                            alt,_=account(sorted(rows,key=priority),'fixed',bp,slip,omit)
                            ranks.append(dict(group=group,omit=omit,bps=bp,slip=slip,first=high,
                                changed=len(set(z.coin)^set(alt.coin)),net_delta=alt.net.sum()-z.net.sum()))
                    stats.append(dict(group=group,venue=venue,**m))
                    if not omit and bp==7:
                        z.to_csv(group+venue+'.csv',index=False,float_format='%.8f')
    pd.DataFrame(ranks).to_csv('priority.csv',index=False,float_format='%.6f')
    tab=pd.DataFrame(stats)
    tab.to_csv('results.csv',index=False,float_format='%.6f')
    print(tab[(~tab.omit)&(tab.bps==7)|((tab.omit)&(tab.bps==14))][['group','venue','omit','bps','slip','n','net','dd','ex5weeks']].round(2).to_string(index=False))
if __name__=='__main__':
    main(*map(Path,sys.argv[1:]))
