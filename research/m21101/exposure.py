"""M21.131. Direct replay of the $600 RE134 subaccount on original inputs."""
from contextlib import chdir
from pathlib import Path
import sys
import numpy as np
import pandas as pd
import core81

NAMES=['BTC','GLD','QQQ','SPY']


def close_values(coin,shares,prices):
    # Input ETF order of experiment121.inputs is SPY, QQQ, GLD.
    return np.r_[coin,(shares*prices)[::-1]]


def positions(e,data,cost,lag):
    dates,lookup,op,close,rf,daily,prices,plan=data
    if cost not in ('base','stress') or lag not in (2,3) or lookup[-1]!=len(dates)-1:
        raise ValueError('core schedule')
    fee,fixed=e.s.FEES[cost]
    cf=.001 if cost=='base' else .002
    wallet,cash,coin=30.,570.,0.
    shares=np.zeros(3)
    orders={}
    previous=None
    for i,signal in sorted(plan.items()):
        q=max(.25,signal[0]-.25)
        reb=i==0 or dates[i-1].year!=dates[i].year or previous!=q
        orders[i+lag-2]=q,30.*signal[2],reb
        previous=q
    etf=cash
    for j,i in enumerate(lookup):
        if j:
            wallet+=e.p.old.interest(wallet,daily[j],1)
            coin*=prices[j]/prices[j-1]
        if i>=0:
            if i:
                cash+=e.p.old.interest(cash,rf[i],(dates[i]-dates[i-1]).days)
            if i in orders:
                q,target,reb=orders[i]
                if reb:
                    w=np.full(3,q/3)
                    post=e.solve(shares*op[i],cash,w,fee,fixed)
                    shares=post*w/op[i]
                    cash=post*(1-q)
                coin,wallet,_=e.s.trade(coin,wallet,target,cf)
            if i==len(dates)-1:
                cash+=(shares@close[i])*(1-fee)-fixed*(shares>1e-10).sum()
                shares[:]=0.
            etf=cash+shares@close[i]
        excess=(coin-.05*(coin+wallet+etf))/(1-.05*cf)
        cap=min(30.,coin-max(0.,excess))
        coin,wallet,_=e.s.trade(coin,wallet,0. if j==len(lookup)-1 else cap,cf)
        if i>=0:
            holdings=close_values(coin,shares,close[i])
            nav=etf+coin+wallet
            if (cash < -1e-7 or wallet < -1e-7 or holdings.min() < -1e-7
                    or coin>min(30.,.05*nav)+1e-7 or holdings.sum()>nav+1e-7):
                raise ValueError('core budget')
            yield [dates[i],nav,*holdings]


def run(root,out):
    out=out.resolve()
    keys=['era','mult','lag','date']
    ref=pd.read_csv(out/'core.csv',parse_dates=['date']).set_index(keys).small.sort_index()
    sys.dont_write_bytecode=True
    with chdir(root):
        core81.require()
        sys.path.insert(0,str(Path.cwd()))
        import engine as e
        if e.old.r.END!=core81.END or any(z>core81.END for _,z in e.s.ERAS.values()):
            raise ValueError('date guard')
        c,o,rate,btc,b,_=e.old.prev.inputs()
        if max(c.index.max(),btc.index.max())>pd.Timestamp(core81.END):
            raise ValueError('cutoff')
        rows=[]
        for era,(a,z) in e.s.ERAS.items():
            dates=c.loc[max(a,'2016-01-01'):z].index
            data=e.old.inputs(c,o,rate,btc,b,dates)
            for mult,cost in enumerate(('base','stress'),1):
                for lag in (2,3):
                    rows.extend([era,mult,lag,*x] for x in positions(e,data,cost,lag))
    df=pd.DataFrame(rows,columns=keys+['nav']+NAMES).set_index(keys).sort_index()
    if not ref.index.equals(df.index) or not df.index.is_unique or len(df)!=10972:
        raise ValueError('core calendar')
    if not np.allclose(df.nav,ref,rtol=0,atol=1e-7):
        raise ValueError('core equity')
    df[NAMES].to_csv(out/'exposure.csv',float_format='%.12f')
    print(len(df),'core closing balances reconciled, max difference',abs(df.nav-ref).max())


if __name__=='__main__':
    run(*map(Path,sys.argv[1:]))
