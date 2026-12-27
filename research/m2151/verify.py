"""Cross-check signals, targets, realized wealth, fees and month-level stress."""
from pathlib import Path
import math,sys
import numpy as np
import pandas as pd
import markets,claude51,copilot71
from copilot31 import fees
from trend51 import months,decision,NAMES
from portfolio71 import weights


def same(x,y):
    if not np.allclose(x,y,atol=1e-7,rtol=0):
        raise ValueError((x,y))


def verify(panel,out):
    ledger=pd.read_csv(out/'ledger.csv')
    orders=pd.read_csv(out/'orders.csv')
    scores=pd.read_csv(out/'scores.csv')
    core=pd.read_csv(out/'core.csv')
    count=0
    for era in markets.ERAS:
        for i,j in months(panel,era):
            for lag in (2,3):
                s=decision(panel.values,i,lag)
                ref=[claude51.signal(panel.iloc[i-lag-20:i-lag+1,k].tolist()) for k in range(4)]
                same(ref,np.column_stack([s[k] for k in ('efficiency','strength','vol')]))
                same(weights(s,'budget'),copilot71.weights(s['efficiency'].tolist(),s['vol'].tolist()))
                count+=4
    if count!=1048:
        raise ValueError('calendar')
    by=['era','lag','mult']
    for key,g in ledger.groupby(by):
        era,lag,mult=key
        ref=core.groupby(by).get_group(key).copy()
        ref.index=pd.to_datetime(ref.date)
        ref=ref.groupby(ref.index.to_period('M')).last()
        same(g.RE134,ref.full)
        same(g.core_cash,ref.small+400)
        for model,events in orders.groupby(by).get_group(key).groupby('model'):
            capital=400 if model=='satellite' else 1000
            holdings=np.zeros(4)
            cash=capital
            for event in events.itertuples():
                px=panel.loc[event.date].values
                before=holdings*px
                after=np.array([getattr(event,k) for k in NAMES])
                same(fees(before.tolist(),after.tolist(),mult),event.fee)
                same(before.sum()+cash,after.sum()+event.cash+event.fee)
                holdings,cash=after/px,event.cash
            same(cash,g[model].iloc[-1] if model!='satellite' else g.mix.iloc[-1]-ref.small.iloc[-1])
        for r in scores.groupby(by).get_group(key).itertuples():
            gross=np.diff(np.r_[1000.,g[r.model]])
            same(gross.sum(),r.net)
            def returns(name):
                return np.diff(np.r_[1000.,g[name]])/np.r_[1000.,g[name].to_numpy()[:-1]]
            delta=(returns(r.model)-returns(r.control))*100
            same(delta.mean(),r.mean_pp)
            ids=np.random.default_rng(2151).integers(0,len(g),size=(10000,len(g)))
            sample=delta[ids].sum(axis=1)/len(g)
            from statistics import quantiles
            bounds=quantiles(sample.tolist(),n=40,method='inclusive')
            same([bounds[0],bounds[-1]],[r.low_pp,r.high_pp])
            same(100*(math.exp(math.log(g[r.model].iloc[-1]/1000)*12/len(g))-1),r.cagr_pct)
            same(sum(min(x,0) if k<5 else x for k,x in enumerate(sorted(gross,reverse=True))),r.ex5)
            if r.passed!=(r.cagr_pct>=12 and r.dd_pct<15 and r.ex5>0 and r.low_pp>0):
                raise ValueError('rule')
    print(count,'signals checked,',len(orders),'order snapshots,',len(scores),'cases')


if __name__=='__main__':
    verify(markets.data(Path(sys.argv[1])),Path(sys.argv[2]))
