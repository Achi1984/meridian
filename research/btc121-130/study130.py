"""BTC121–130. Fixed snapshots, no use of eventual failures in decisions."""
from pathlib import Path
import sys
import numpy as np
import pandas as pd
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'btc111-120'))
from path120 import archive
from study90 import COINS,rank_at_15,leg

def segment(data,start,end,side):
    p,m,f=[v.loc[start:end] for v in data]
    if (len(p)!=1+int((end-start)/pd.Timedelta(minutes=5)) or
        not p.volume.iloc[[0,-1]].gt(0).all() or any(v.isna().any().any() for v in (p,m,f))):
        raise ValueError(start)
    carry=(m.open*f).to_numpy(copy=True)
    carry[0]=0
    worst=m.low if side==1 else m.high
    return p.open.iloc[0],p.open.iloc[-1],np.r_[worst.iloc[:-1],m.open.iloc[-1]],carry.cumsum()

def returns(data,dates,side,names,ref=None):
    info=[segment(data[s],*dates,side) for s in names]
    for lev in (3,5,10):
        for bp in (11,22):
            v=[]
            for raw in info:
                args=(side,lev,bp/10000,*raw)
                value,hit=leg(*args)
                if ref and abs(value-ref(*args[:5],list(args[5]),list(args[6])))>1e-10:
                    raise ValueError('reference mismatch')
                v.append(value)
            yield lev,bp,v

def run(ref=None):
    events=pd.read_csv(ROOT/'btc81-90/events90.csv')
    states=pd.read_csv(ROOT/'btc111-120/paths.csv').query('minute==240')
    if not events.date.equals(states.date.reset_index(drop=True)):
        raise ValueError('calendar')
    old=pd.read_csv(ROOT/'btc81-90/portfolios.csv').set_index(['date','bp'])
    rows=[]
    for year in (2024,2025,2026):
        btc=archive(year,'BTC','klines').open
        data={c:[archive(year,c,k) for k in ('klines','markPriceKlines','fundingRate')] for c in COINS[1:]}
        for r in events.query('reason=="observed"').itertuples():
            t=pd.Timestamp(r.date)
            if t.year!=year:
                continue
            def at(m):
                return t+pd.Timedelta(minutes=m)
            inside=r.side*(btc.at[at(240)]-r.threshold)<=0
            if inside!=(states.loc[states.date==r.date,'state'].item()=='inside'):
                raise ValueError('state')
            x=pd.DataFrame({c:v[0].open.loc[t:at(15)] for c,v in data.items()})
            x['BTC']=btc.loc[t:at(15)]
            rank=rank_at_15(x,r.side)
            top=list(rank.index[3:])
            if top!=r.top3.split(','):
                raise ValueError('rank')
            tasks=[('hold',20,4340,r.side,top)]
            if inside:
                tasks.extend([('cut',20,245,r.side,top),('counter',245,4340,-r.side,top),
                              ('bottom',245,4340,-r.side,list(rank.index[:3]))])
            for tag,start,end,side,names in tasks:
                for lev,bp,v in returns(data,(at(start),at(end)),side,names,ref):
                    if tag=='hold' and lev==3 and abs(np.mean(v)-old.loc[(r.date,bp),'hold'])>1e-10:
                        raise ValueError('baseline')
                    rows.append([r.date,int(inside),tag,side,lev,bp,'/'.join(names),*v])
    df=pd.DataFrame(rows,columns='date inside tag side lev bp names a b c'.split())
    if not ref:
        df.to_csv('baskets.csv',index=False,float_format='%.14g')
    print(len(df)*3,'leg settlements')

if __name__=='__main__':
    run()
