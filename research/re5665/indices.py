from collections import defaultdict
import pandas as pd
import numpy as np
from fetch import universe,breadth
from ref57 import signals as reference

ERAS={'early':('2015-01-01','2019-12-31'),'late':('2020-01-01','2026-11-30')}
FEES={'base':(.0003,.35),'stress':(.0006,.70),'floor':(.0001,0),'fx':(.0018,0)}
COLS='era model cost n net dd_pct no5 no5weeks'.split()

def signals(x,b):
    sma=x>x.rolling(200).mean()
    enter=x>x.shift().rolling(20).max()
    leave=x<x.shift().rolling(10).min()
    state=pd.Series(np.where(enter,1.,np.where(leave,0.,np.nan)),index=x.index).ffill().fillna(0).astype(bool)
    return pd.DataFrame({'trend':sma,'breakout':state,'wide':sma & (b>=.5)},index=x.index)

def stats(eq,trades):
    net=eq[-1]-1000
    assert abs(sum(p for t,p in trades)-net)<1e-5
    weeks=defaultdict(float)
    for t,p in trades: weeks[t.strftime('%G-%V')]+=p
    def drop(seq):return net-sum(sorted([x for x in seq if x>0],reverse=True)[:5])
    curve=np.r_[1000,eq]
    return len(trades),net,100*(1-curve/np.maximum.accumulate(curve)).max(),drop([p for t,p in trades]),drop(weeks.values())

def account(d,model,cost,cap):
    f,fix=FEES[cost]
    eq=[];trades=[];ledger=[]
    cash=1000.;qty=0
    for i,r in enumerate(d.itertuples()):
        want=getattr(r,model)
        if not qty and want:
            basis=cash
            allocated=basis*(r.weight if cap else 1)
            qty=(allocated-fix)/(r.ao*(1+f))
            assert qty>0
            cash-=allocated
            entry=r.Index
        final=i==len(d)-1
        if qty and (not want or final):
            price=r.adj if final and want else r.ao
            cash+=qty*price*(1-f)-fix
            trades.append((r.Index,cash-basis))
            ledger.append((entry,r.Index,allocated,basis,cash-basis))
            qty=0
        eq.append(cash+qty*r.adj)
    return stats(eq,trades),ledger

def intraday(sym,calendar):
    from pathlib import Path
    import sys
    sys.path.insert(0,str(Path('../re5155').resolve()))
    from transfer import read
    path=Path.cwd()
    import os
    try:
        os.chdir('../re5155')
        a=read(sym)
    finally:
        os.chdir(path)
    idx=a.index.normalize()
    prior=dict(zip(calendar[1:],calendar[:-1]))
    data={}
    for t,part in a.groupby(idx):
        if len(part)!=78 or not part.index.equals(pd.date_range(t+pd.Timedelta('9h30min'),periods=78,freq='5min')):continue
        data[t]=(part.Open.iloc[0],part.Close.iloc[5],part.Open.iloc[9],part.Open.iloc[75],part.Close.iloc[-1])
    rows=[]
    for t,(op,block,buy,sell,close) in data.items():
        prev=prior.get(t)
        if prev not in data:continue
        rows.append((t,op>data[prev][-1],block>op,buy,sell))
    return pd.DataFrame(rows,columns=['date','gap','up','buy','sell']).set_index('date')

def index_runs(c,o,b):
    rows=[];ledger=[];coverage=[]
    for sym in ['QQQ','SPY']:
        x=c[sym]
        sig=signals(x,b.breadth)
        ref=reference(x.tolist(),[v if pd.notna(v) else None for v in b.breadth])
        np.testing.assert_array_equal(sig.values,ref)
        d=sig.shift(1)
        d['hold']=True
        d['weight']=(.10/(x.pct_change().rolling(20).std()*np.sqrt(252))).shift().clip(upper=1)
        d['ao']=o[sym];d['adj']=x
        intra=intraday(sym,x.index)
        for era,(start,end) in ERAS.items():
            intr=intra.loc[start:end]
            coverage.append([sym,era,intr.index.min(),intr.index.max(),len(intr)])
            for cost,(f,fix) in FEES.items():
                for model in ['hold','trend','breakout','wide']:
                    for cap in [False,True]:
                        tag=sym+'_'+model+('_vol' if cap else '')
                        result,jour=account(d.loc[start:end],model,cost,cap)
                        rows.append((era,tag,cost,*result))
                        if cost in ('base','stress'):
                            ledger.extend((era,tag,cost,*t) for t in jour)
                for gap in (False,True):
                    eq=[1000.];trades=[]
                    for r in intr.itertuples():
                        if r.up and (not gap or r.gap):
                            if eq[-1]<=2*fix: break
                            value=(eq[-1]-fix)/(1+f)*r.sell/r.buy*(1-f)-fix
                            value=max(0.,value)
                            trades.append((r.Index,value-eq[-1]))
                            eq.append(value)
                    rows.append((era,sym+('_gap' if gap else '_open'),cost,*stats(eq,trades)))
    pd.DataFrame(ledger,columns='era model cost entry exit allocated basis pnl'.split()).to_csv('index_trades.csv',index=False,float_format='%.6f')
    pd.DataFrame(coverage,columns='symbol era start end sessions'.split()).to_csv('sessions.csv',index=False)
    return pd.DataFrame(rows,columns=COLS)

if __name__=='__main__':
    c,o,m=universe()
    b=breadth(c,m)
    b.loc['2015':].to_csv('breadth.csv',float_format='%.8f')
    index_runs(c,o,b).to_csv('indices.csv',index=False,float_format='%.6f')
