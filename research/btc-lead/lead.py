"""BTC01 #3499 · One fixed daily breakout. Offline diagnostics only."""
from hashlib import sha256
from pathlib import Path
import numpy as np
import pandas as pd

BTC='BTCUSDT'
EXCLUDED={BTC,'BTCDOMUSDT','USDCUSDT','USTCUSDT','DEFIUSDT','FOOTBALLUSDT'}
PINS={'prices':'8a8e1e917321c2558b7930e84d673173280802de502360df5df65e962406e261',
      'volumes':'6406f62292783c26d772503c606d7834749cceca4bd3c43b30d15ec2d1313f6a'}


def inputs():
    frames=[]
    for name,pin in PINS.items():
        path=Path(name+'.csv.gz')
        if sha256(path.read_bytes()).hexdigest()!=pin:
            raise ValueError('input changed')
        frames.append(pd.read_csv(path,index_col=0,parse_dates=True,float_precision='round_trip'))
    p,v=frames
    if (not p.index.equals(pd.date_range('2023-09-26','2025-01-07',tz='UTC'))
        or not p.columns.equals(v.columns) or not p.index.equals(v.index) or p.shape[1]!=319
        or (p<=0).any().any() or np.isinf(p.values).any() or (v<0).any().any()):
        raise ValueError('input integrity')
    return p,v


def signals(prices,first,last):
    x=np.asarray(prices,float)
    if first<20 or last+4>=len(x) or last<first or not np.isfinite(x).all() or min(x)<=0:
        raise ValueError('BTC series')
    out=[]
    i=first
    while i<=last:
        window=x[i-20:i]
        side=int(x[i]>max(window))-int(x[i]<min(window))
        if side:
            out.append((i,side))
        i+=4 if side else 1
    return out


def universe(p,v,i):
    # last return ends one full day before the signal
    r=p.iloc[i-91:i].pct_change(fill_method=None).iloc[1:]
    vol=v.iloc[i-30:i]
    pool=(r.count()==90)&(vol.count()==30)&(vol.median()>=1e7)
    a=r.loc[:,pool].drop(columns=list(EXCLUDED),errors='ignore')
    b=r[BTC]
    rank=pd.DataFrame({'corr':a.corrwith(b),'beta':a.sub(a.mean()).mul(b-b.mean(),axis=0).sum()/((b-b.mean())**2).sum()})
    rank.index.name='symbol'
    rank=rank.replace([np.inf,-np.inf],np.nan).dropna()
    return rank.sort_values(['corr','beta','symbol'],ascending=[False,False,True])


def payoff(path,side,lev,stress):
    # rows: entry, 1d, 2d, 3d. Columns: separate isolated margin subaccounts.
    p=np.asarray(path,float)
    if p.ndim!=2 or len(p)!=4 or p.shape[1]==0 or side not in (-1,1) or lev not in (1,3,5,10):
        raise ValueError('path')
    missing=(~np.isfinite(p)|(p<=0)).any(axis=0)
    ratio=np.where(missing,1.,p)
    ratio=ratio[1:]/ratio[0]
    fee=.0011*(2 if stress else 1)
    funding=.0003*(2 if stress else 1)
    net=lev*(side*(ratio-1)-fee*(1+ratio)-np.arange(1,4)[:,None]*funding)
    hit=((1+net)<=.005*lev*ratio).any(axis=0)&~missing
    return np.where(hit|missing,-1.,net[-1]),hit,missing


def trials(p,v):
    sig=signals(p[BTC],p.index.get_loc('2024-01-01'),p.index.get_loc('2024-12-31'))
    records=[]
    picks=[]
    for i,side in sig:
        rank=universe(p,v,i)
        top=rank[rank.beta>0].head(5)
        if len(top)!=5:
            raise ValueError('insufficient universe')
        key=dict(signal=p.index[i].date(),entry=p.index[i+1].date(),exit=p.index[i+4].date(),
                 direction='long' if side>0 else 'short',half='H1' if p.index[i].month<=6 else 'H2')
        for s,row in top.iterrows():
            picks.append(dict(**key,symbol=s,corr=row['corr'],beta=row.beta))
        for name,coins in [('top5',top.index),('liquid',rank.index),('BTC',[BTC])]:
            path=p.iloc[i+1:i+5][coins].values
            for stress in (False,True):
                for lev in (1,3,5,10):
                    returns,hit,gap=payoff(path,side,lev,stress)
                    records.append(dict(**key,basket=name,cost='stress' if stress else 'base',
                        leverage=lev,legs=len(coins),hits=int(hit.sum()),missing=int(gap.sum()),
                        pnl=float(returns.mean())))
    return pd.DataFrame(records),pd.DataFrame(picks)


def stats(g):
    x=g.pnl.to_numpy()
    nav=np.r_[1.,np.cumprod(1+x)]
    return dict(n=len(x),hits=g.hits.sum(),missing=g.missing.sum(),legs=g.legs.sum(),
        mean_pct=100*x.mean(),median_pct=100*np.median(x),positive=int((x>0).sum()),
        return_pct=100*(nav[-1]-1),dd_pct=100*max(1-nav/np.maximum.accumulate(nav)),
        worst_pct=100*min(x),ruined=bool(min(nav)==0))


def summary(trades):
    out=[]
    for (basket,cost,lev),g in trades.groupby(['basket','cost','leverage']):
        for name,part in [('all',g),*g.groupby('half'),*g.groupby('direction')]:
            out.append(dict(basket=basket,cost=cost,leverage=lev,subset=name,**stats(part)))
    return pd.DataFrame(out)


def dependence(p,v):
    # Ex-post description only. Never fed into selection.
    r=p.pct_change(fill_method=None)
    state=v.shift(1).rolling(30).median()>=1e7
    out=[]
    for half,idx in [('all',r.loc['2024'].index),('H1',r.loc['2024-01':'2024-06'].index),
                     ('H2',r.loc['2024-07':'2024-12'].index)]:
        for s in p.columns.difference(list(EXCLUDED)):
            t=pd.DataFrame({'btc':r[BTC],'alt':r[s],'next':r[s].shift(-1)}).loc[idx]
            t=t[state.loc[idx,s]].dropna(subset=['btc','alt'])
            if len(t)<90:
                continue
            def beta(z):
                return z.alt.cov(z.btc)/z.btc.var() if len(z)>2 else np.nan
            out.append(dict(period=half,symbol=s,n=len(t),corr=t.btc.corr(t.alt),beta=beta(t),
                beta_up=beta(t[t.btc>0]),beta_down=beta(t[t.btc<0]),lag_n=t.next.count(),lag_corr=t.btc.corr(t.next)))
    return pd.DataFrame(out).sort_values(['period','corr'],ascending=[True,False])


def quarter(x):
    x=np.asarray(x,float)
    if len(x)<30 or not np.isfinite(x).all() or min(x)<-1:
        raise ValueError('history')
    if x.mean()<=0:
        return 0.
    lo,hi=0.,1.
    for _ in range(48):
        f=(lo+hi)/2
        if (x/(1+f*x)).mean()>0:
            lo=f
        else:
            hi=f
    return lo/4


def sizing(trades):
    out=[]
    for (cost,lev),g in trades[trades.basket=='top5'].groupby(['cost','leverage']):
        g=g.reset_index(drop=True)
        a=g.iloc[30:].copy()
        w=[]
        for i in a.index:
            if g.exit.iloc[i-1]>=g.entry.iloc[i]:
                raise ValueError('future')
            w.append(quarter(g.pnl.iloc[:i]))
        for rule,f in [('quarter_kelly',np.array(w)),('fixed_quarter',.25),
                       ('same_average_ex_post',np.mean(w))]:
            m=stats(a.assign(pnl=a.pnl*f))
            out.append(dict(cost=cost,leverage=lev,rule=rule,n=m['n'],margin_pct=100*np.mean(f),
                            return_pct=m['return_pct'],dd_pct=m['dd_pct']))
    return pd.DataFrame(out)


if __name__=='__main__':
    p,v=inputs()
    t,s=trials(p,v)
    for name,table in [('picks',s),('summary',summary(t)),('dependence',dependence(p,v)),
                       ('trades',t[t.basket=='top5']),('sizing',sizing(t))]:
        table.to_csv(name+'.csv',index=False,float_format='%.9g')
