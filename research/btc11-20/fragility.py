"""Descriptive post-run concentration checks. No alternative entry rules."""
import numpy as np
import pandas as pd

def row(label,case,r):
    r=np.asarray(r)
    return dict(model=label,case=case,n=len(r),best_pct=100*r.max(),
        pct=100*((1+r).prod()-1),without_best_pct=100*((1+np.delete(r,r.argmax())).prod()-1))

def capped(x):
    cash=1000.
    for r in x:
        cash+=min(1000.,cash)*r
    return cash

if __name__=='__main__':
    d=pd.read_csv('algo.csv',parse_dates=['time'])
    out=[]
    for col in ['r0_7','r0_14','r30_7','r30_14']:
        for name,g in [('all',d),('up',d[d.state==1])]:
            r=g[col]
            out.append(dict(**row('ALGO '+name,col,r),capped_end=capped(r)))
    a=d[d.state==1].copy()
    a['month']=a.time.dt.strftime('%Y-%m')
    a.groupby('month').agg(n=('time','size'),**{x:(x,lambda v:100*((1+v).prod()-1))
        for x in ['r0_7','r0_14','r30_7','r30_14']}).to_csv('months.csv',float_format='%.7g')
    for key,g in pd.read_csv('long_trades.csv').groupby(['minutes','lev','bp']):
        out.append(row('BTC long','/'.join(map(str,key)),.01*g.pnl))
    pd.DataFrame(out).to_csv('concentration.csv',index=False,float_format='%.8g')
