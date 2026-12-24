"""Frozen exposure D7 exit replay. No trading endpoints."""
from pathlib import Path
import sys
import pandas as pd
import numpy as np
from datetime import date
HERE=Path(__file__).resolve().parent
ROOT=HERE.parent
sys.path.insert(0,str(ROOT/'ok70'))
from stress70 import inputs
from study65 import signals_ok,run50,weekly,holm,test_matrix
from independent75.reference import plan
from exits import slices
MODES=['instant','equal','liquid','squeeze','both']

def replay():
    raw=inputs()
    ok,_=signals_ok()
    sig={('OKX',s.coin,str(s.day)):(s.stop,s.funding,s.sq) for s in ok}
    rows=run50.inputs()
    for r,s in zip(rows,run50.setup(rows,'funding','normal')):
        sig['Binance',s.coin,str(s.day)]=s.stop,s.funding,r.alarm
    trades=[]; legs=[]
    for venue in ['OKX','Binance']:
        for bp in [10,20]:
            cohort=pd.read_csv(ROOT/f'ok70/{venue}_both_{bp}.csv')
            for r in cohort.itertuples():
                k=venue,r.coin,r.day
                (t,fill,why),carry,sq=sig[k]
                if r.minutes!=t or not '2021-12-01'<=r.day<='2026-11-25': raise ValueError(k)
                px,prior,_=raw[k]
                p=px[:7201].copy()
                p[t]=p[0]*fill
                units=r.amount/p[0]
                fp=None if pd.isna(r.partial) else int(r.partial)
                for mode in MODES:
                    kind={'squeeze':'instant','both':'liquid'}.get(mode,mode)
                    part=fp
                    if mode in ('squeeze','both') and sq and sq<min(t,fp or t): part=sq
                    buys=slices(units,p,prior[1:],t,part,kind)
                    ref=plan(units,t,part,p,prior[1:],kind)
                    if [j for j,q in buys]!=[j for j,q in ref]: raise ValueError((k,mode))
                    np.testing.assert_allclose([q for j,q in buys],[q for j,q in ref],rtol=1e-10,atol=1e-12)
                    if abs(sum(q for j,q in buys)/units-1)>1e-10: raise ValueError('quantity')
                    key=dict(venue=venue,coin=r.coin,day=r.day,bp=bp,mode=mode)
                    cost=fund=0.
                    for j,q in buys:
                        cost+=q*p[j]
                        fund+=q*p[0]*carry[j]
                        legs.append(dict(**key,minute=j,units=q,paid=q*p[j],price=p[j],
                            prior=prior[j],stop=(j==t and why=='stop')))
                    fees=(cost+r.amount)*bp/10000
                    net=r.amount-cost-fees+fund
                    if mode=='instant':
                        np.testing.assert_allclose([net,fees,fund],[r.net,r.fees,r.funding],atol=1e-7,rtol=0)
                        control=net
                    trades.append(dict(**key,net=net,delta=net-control,fees=fees,funding=fund,
                        legs=len(buys),last=buys[-1][0],alarm=(part!=fp),stop=why=='stop'))
    return pd.DataFrame(trades),pd.DataFrame(legs)

if __name__=='__main__':
    a,b=replay()
    a.to_csv('trade.tmp',index=False)
    b.to_csv('leg.tmp',index=False)
    jobs=b[['venue','coin','day','minute']].drop_duplicates().sort_values(['venue','coin','day','minute'])
    jobs.to_csv('jobs.csv',index=False)
    print(jobs.groupby('venue').size())
