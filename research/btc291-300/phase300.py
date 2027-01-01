"""Audit selected signals, no change to strategy."""
from pathlib import Path
import sys
import pandas as pd
sys.path.insert(0,str(Path('../btc271-280').resolve()))
from frozen280 import series,collect

def state(o,s,side,ref=None):
    k=o.index.searchsorted(s,side='left')
    x=o.iloc[k-200:k]
    if len(x)!=200 or not pd.Timedelta(0)<s-x.index[-1]<=pd.Timedelta('1D'):
        raise ValueError('clock')
    r=x.iloc[-1]/x.iloc[-21]-1
    warm=x.iloc[-1]>x.mean()
    aligned=side*r>0
    if ref and ref(x.tolist(),side)!=(warm,aligned):
        raise ValueError('phase reference')
    return x.index[-1],warm,r,aligned

def run(ref=None):
    months=[f'{y}-{m:02}' for y in range(2021,2027) for m in range(1,13) if (y,m)!=(2026,12)]
    files=collect(f'monthly/klines/BTCUSDT/1d/BTCUSDT-1d-{m}.zip' for m in months)
    o=series(files,'BTC','1d',months).o
    prev=o.shift().rolling(20)
    raw=(o>prev.max()).astype(int)-(o<prev.min()).astype(int)
    a=pd.read_csv('../btc271-280/signals.csv',parse_dates=['start'])
    b=pd.read_csv('../btc281-290/short.csv',parse_dates=['start'])
    d=pd.concat([a,b])
    d=d[((d.symbol=='ALGO')&(d.side==1)|(d.symbol=='XRP')&(d.side==-1))&d.selected&(d.start.dt.month<12)]
    out=[]
    for r in d.sort_values('start').itertuples():
        t=r.start-pd.Timedelta('1min')
        day,warm,ret,aligned=state(o,t,r.side,ref)
        hits=raw.loc[f'{t.year-1}-12-01':day]
        last=hits[hits!=0]
        if last.empty or last.iloc[-1]!=r.side or warm!=(r.side==1):
            raise ValueError('regime')
        out.append(dict(symbol=r.symbol,start=r.start,side=r.side,day=day,breakout=last.index[-1],
                        warm=warm,btc20=ret,aligned=aligned,paid=r.paid,fund_at=r.fund_at,fast=r.vol>=5))
    z=pd.DataFrame(out)
    if z.duplicated(['symbol','start']).any() or len(z)!=126:
        raise ValueError(('signals',len(z)))
    z.to_csv('phase.csv',index=False,float_format='%.15g')
    print(z.groupby(['symbol',z.start.dt.year,'aligned']).size())

if __name__=='__main__':
    run()
