"""Reconcile subaccounts by solving the post-fee balance directly per order."""
from pathlib import Path
from itertools import product
import sys
import numpy as np
import pandas as pd
import markets,risk,timing
from copilot71 import weights
import trend51,copilot131


def same(x,y):
    np.testing.assert_allclose(x,y,atol=1e-6,rtol=0)


def solve(before,total,w,mult,fixed):
    if np.max(abs(total*w-before))<=1e-8:
        return before,total-before.sum()
    rate=np.array([.001,.0003,.0003,.0003])*mult
    for side in (-1,1):
        signs=np.where(w>0,side,-1)
        n=np.count_nonzero((before[1:]>0)|(w[1:]>0))
        v=(total-n*mult*fixed+(rate*signs)@before)/(1+(rate*signs)@w)
        end=w*v
        if np.all(signs*(end-before)>=-1e-9):
            changed=np.abs(end-before)>1e-8
            if np.count_nonzero(changed[1:])==n:
                return end,v-end.sum()
    raise ValueError('inconsistent fee')


def replay(panel,era,lag,mult,offset,fixed):
    p=panel.to_numpy()
    units=np.zeros(4)
    cash=400/3
    for i,j in trend51.months(panel,era):
        s=trend51.decision(p,i,lag)
        w=np.array(weights(s['efficiency'].tolist(),s['vol'].tolist()))
        price=p[i+offset]
        old=units*price
        new,cash=solve(old,old.sum()+cash,w,mult,fixed)
        units=new/price
    old=units*p[j]
    return solve(old,old.sum()+cash,np.zeros(4),mult,fixed)[1]


def verify(panel,out):
    import claude101
    risk.run(panel,out,copilot131.shares)
    scores=pd.read_csv(out/'scores.csv')
    prior=pd.read_csv(Path(timing.portfolio71.__file__).with_name('scores.csv'))
    staged=pd.read_csv(out/'staging.csv')
    effect=pd.read_csv(out/'effects.csv')
    if len(scores)!=48 or len(effect)!=4 or len(staged)!=8:
        raise ValueError('coverage')
    for (era,mult),g in scores.groupby(['era','mult']):
        values=[float(g.query('core_open==@c and signal_lag==@s and mode==@m').net.item())
                for c,s,m in product([1,2],[2,3],['day1','day2'])]
        e=effect.query('era==@era and mult==@mult').iloc[0]
        same(claude101.effects(values),[e.core_abs,e.signal_abs,e.execution_abs])
        same(e.core_delta+e.signal_delta,e.coupled_delta)
        for lag in (2,3):
            old=prior.query('era==@era and mult==@mult and lag==@lag and model=="mix"').iloc[0]
            new=g.query('signal_lag==@lag and core_open==@lag-1 and mode=="day1"').iloc[0]
            for k in ('net','dd_pct','cagr_pct','ex5','mean_pp','low_pp','high_pp'):
                same(old[k],new[k])
            z=staged.query('era==@era and mult==@mult and lag==@lag').iloc[0]
            for fee,target in ((.35,z.staged),(.35/3,z.fee_control)):
                same(sum(replay(panel,era,lag,mult,k,fee) for k in (0,1,2)),target)
            same(z.timing+z.fees_effect,z.delta)
    print('48 risk shares, 4 timing decompositions, 16 staged balances and 8 prior cases matched')


if __name__=='__main__':
    verify(markets.data(Path(sys.argv[1])),Path(sys.argv[2]))
