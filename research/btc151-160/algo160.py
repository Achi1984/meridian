"""Fixed ALGO120 signal calendar, BTC regime as published in BTC20."""
from pathlib import Path
import os,sys
import pandas as pd
import numpy as np
from passive160 import passive,net,paired
ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT/d) for d in ('qt161-180','btc-lead')]
import speed,minutes


def load():
    cwd=Path.cwd()
    try:
        os.chdir(ROOT/'qt161-180')
        d=speed.base()
        p,f=minutes.load()
        bars=pd.concat(pd.read_csv(x,usecols=['open_time','low','high','volume']) for x,_ in minutes.files()[:11])
        bars.index=pd.to_datetime(bars.open_time,unit='ms')
        if not bars.index.equals(p.index):
            raise ValueError('clock')
        return d,p,f,bars
    finally:
        os.chdir(cwd)


def close_price(p,t,entry,early):
    return t+pd.Timedelta(minutes=61 if early and p.at[t+pd.Timedelta(minutes=60)]<entry else 120)


def run(ref=None):
    d,p,f,bars=load()
    rows=[]
    for r in d.itertuples():
        t=r.time+pd.Timedelta(minutes=1)
        op=p.at[t]
        bar=bars.loc[t]
        args=(1,op,bar.low,bar.high,.00001)
        limit=passive(*args)
        if ref and ref(*args)!=limit:
            raise ValueError(t)
        for early in (0,1):
            t1=close_price(p,t,op,early)
            t2=close_price(p,t,limit,early) if limit else t1
            if min(bars.at[v,'volume'] for v in [t,t1,t2])<=0:
                raise ValueError('zero volume')
            for scale in (1,2):
                def pnl(x,end,fee):
                    return net(1,x,p.at[end],1000,1000*(f.at[end]-f.at[t])/x,fee*scale,7*scale)
                rows.append(dict(start=t,state=r.state,early=early,scale=scale,opening=op,limit=limit,
                    filled=int(limit is not None),taker_exit=t1,maker_exit=t2 if limit else None,
                    taker=pnl(op,t1,7),maker=pnl(limit,t2,2) if limit else 0,
                    same_fee=pnl(limit,t2,7) if limit else 0))
    a=pd.DataFrame(rows)
    out=[]
    for (early,scale),g in a.groupby(['early','scale']):
        for regime,z in [('all',g),('btc_up',g[g.state==1])]:
            out.append(dict(early=early,scale=scale,regime=regime,**paired(z)))
    if not ref:
        a.to_csv('ledger.csv',index=False,float_format='%.12g')
        pd.DataFrame(out).to_csv('summary.csv',index=False,float_format='%.10g')

if __name__=='__main__':
    run()
