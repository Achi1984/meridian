"""Repeat the BTC40 sample, no parameter selection. Run from btc31-40."""
from pathlib import Path
import numpy as np
import pandas as pd
from phase40 import annual, load, YEARS
from transfer30 import quarter
from marks import urls, get

OUT = Path(__file__).resolve().parent


def net(entry, exit, carry, side, bp, leverage):
    return leverage*(side*(exit-entry-carry)-bp*.0001*(entry+exit))/entry


def breach(entry, adverse, carry, side, bp, leverage):
    return 1+net(entry, adverse, carry, side, bp, leverage) <= .01*leverage*adverse/entry


def marks(y, index):
    blocks = []
    pins = set((OUT/'marks.txt').read_text().splitlines())
    for u in urls(y):
        path, digest = get(u)
        if digest+' '+u not in pins:
            raise ValueError(u)
        block = pd.read_csv(path,header=None,usecols=range(5),dtype=str)
        if block.iloc[0,0]=='open_time':
            block=block.iloc[1:]
        blocks.append(block)
    frame=pd.concat(blocks)
    frame.index=pd.to_datetime(frame.pop(0).astype('int64'),unit='ms')
    frame.columns=['open','high','low','close']
    frame=frame.astype(float)
    if (not frame.index.is_unique or not frame.index.is_monotonic_increasing or not frame.index.isin(index).all() or not np.isfinite(frame.values).all()
        or frame.min().min()<=0 or (frame.high<frame.max(axis=1)).any()
        or (frame.low>frame.min(axis=1)).any()):
        raise ValueError('bad mark data '+str(y))
    print('missing mark minutes',len(index)-len(frame),flush=True)
    return frame.reindex(index)


def sample(y):
    trades,_=annual(y)
    bars=load(y,'ALGO','1m')
    mark=marks(y,bars.index)
    rates=load(y,'ALGO','fundingRate')
    funding=(rates*bars.open.loc[rates.index]).reindex(bars.index,fill_value=0.).cumsum()
    for trade in trades.itertuples():
        i=bars.index.get_loc(trade.time)+1
        j=i+120
        if mark.open.iloc[i:j+1].isna().any():
            print('Excluded mark gap',trade.time,trade.state,flush=True)
            continue
        a,b=bars.open.iloc[i],bars.open.iloc[j]
        carry=funding.iloc[i:j+1].to_numpy()-funding.iloc[i]
        if abs(net(a,b,carry[-1],1,7,1)-trade.r1_7)>1e-10:
            raise ValueError('legacy mismatch')
        for side in (1,-1):
            adverse=mark.low if side==1 else mark.high
            path=np.r_[adverse.iloc[i:j].to_numpy(),mark.open.iloc[j]]
            for bp in (7,14):
                for lev in (3,5,10):
                    hit=bool(breach(a,path,carry,side,bp,lev).any())
                    r=net(a,b,carry[-1],side,bp,lev)
                    yield dict(year=y,time=trade.time,state=trade.state,side=side,bp=bp,
                               lev=lev,hit=hit,r=-1. if hit else max(-1.,r))


def summarize(g):
    g=g.sort_values('time')
    t=g.time.to_numpy()
    r=g.r.to_numpy()
    lev=g.lev.iloc[0]
    weights=[]
    for stamp in t:
        past=r[t+np.timedelta64(121,'m')<stamp]
        n=len(past)
        weights.append(min(.25/lev,quarter(past)*n/(n+30)) if n>=30 else 0.)
    curve=np.r_[1.,np.cumprod(1+np.array(weights)*r)]
    return dict(n=len(g),hits=int(g.hit.sum()),wins=int((r>0).sum()),
                mean_usdt=100*r.mean(),total_usdt=100*r.sum(),
                fixed300_usdt=300*r.sum()/lev,worst_usdt=100*r.min(),
                kelly_used=int(np.count_nonzero(weights)),kelly_pct=100*(curve[-1]-1),
                kelly_dd=100*(1-curve/np.maximum.accumulate(curve)).max())


if __name__=='__main__':
    rows=[]
    for year in YEARS:
        df=pd.DataFrame(sample(year))
        for arm,g in [('all',df),('up',df[df.state==1])]:
            for (s,b,l),h in g.groupby(['side','bp','lev']):
                rows.append(dict(year=year,arm=arm,side=s,bp=b,lev=l,**summarize(h)))
        print(year,len(df)//12,flush=True)
    data=pd.DataFrame(rows)
    data.to_csv(OUT/'years70.csv',index=False,float_format='%.9g')
    print(data.query("arm=='up'").groupby(['bp','side','lev'])[
        ['n','hits','total_usdt','fixed300_usdt','kelly_used']].sum())
