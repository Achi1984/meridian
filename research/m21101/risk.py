"""Common close grid. Signed contributions in percentage points."""
from pathlib import Path
import sys
import numpy as np
import pandas as pd
import markets,portfolio71,trend51
from timing import NAMES

MODES=('day1','day2','staged')


def contributions(core,sat):
    a=np.r_[600.,core]
    b=np.r_[400.,sat]
    total=a+b
    ca=np.diff(a)/total[:-1]
    cb=np.diff(b)/total[:-1]
    x=ca+cb
    centered=x-x.mean()
    variance=centered@centered
    if variance<=0:
        raise ValueError('zero variance')
    share=(ca-ca.mean())@centered/variance
    j=int(np.argmax(1-total/np.maximum.accumulate(total)))
    i=int(total[:j+1].argmax())
    return ca,cb,dict(core_share=100*share,sat_share=100*(1-share),
        core_dd=100*(a[i]-a[j])/total[i],sat_dd=100*(b[i]-b[j])/total[i])


def overlap(index,core,sat,a,b):
    if (a.sum(axis=1)>core+1e-6).any() or (b.sum(axis=1)>sat+1e-6).any():
        raise ValueError('capital')
    w=(a+b)/(core+sat)[:,None]
    common=(a>1e-8)&(b>1e-8)
    i,j=np.unravel_index(w.argmax(),w.shape)
    return dict(days=len(index),both_days=int(common.any(axis=1).sum()),
                both_pct=100*common.any(axis=1).mean(),peak_pct=100*w[i,j],
                peak_asset=NAMES[j],peak_date=index[i].date(),
                **{s+'_peak':100*w[:,k].max() for k,s in enumerate(NAMES)},
                **{s+'_mean':100*w[:,k].mean() for k,s in enumerate(NAMES)})


def returns(v):
    x=v.groupby(v.index.to_period('M')).last().values
    return 100*np.diff(np.r_[1000,x])/np.r_[1000,x[:-1]]


def block(delta):
    n=len(delta)
    base=np.random.default_rng(2151).integers(n,size=(10000,(n+2)//3))
    idx=((base[:,:,None]+np.arange(3))%n).reshape(10000,-1)[:,:n]
    return np.percentile(delta[idx].mean(axis=1),[2.5,97.5])


def stress(eq,year):
    end='2020-03-31' if year==2020 else '2022-12-31'
    start=f'{year}-01-01'
    first=1000 if year==2020 else eq[eq.index<start].iloc[-1]
    path=np.r_[first,eq.loc[start:end]]
    return 100*(path[-1]/first-1),markets.dd(path)


def run(panel,out,reference=None):
    core,expo=[pd.read_csv(out/name,parse_dates=['date']).set_index(['era','mult','lag','date'])
               for name in ('core.csv','exposure.csv')]
    results,risks,crises,ledger=[],[],[],[]
    for era,(a,b) in markets.ERAS.items():
        dates=panel.loc[a:b].index
        for mult in (1,2):
            for lag in (2,3):
                paths={m:dict(np.load(out/f'{era}_{mult}_{lag}_{m}.npz')) for m in MODES}
                for execution in (1,2):
                    ix=(era,mult,execution+1)
                    c=core.loc[ix].loc[dates]
                    assets=expo.loc[ix].loc[dates,NAMES].values
                    anchor=c.small+paths['day1']['nav']
                    for mode,data in paths.items():
                        key=dict(era=era,mult=mult,signal_lag=lag,core_open=execution,mode=mode)
                        eq=c.small+data['nav']
                        stats=portfolio71.summary(eq,c.full)
                        ca,cb,shares=contributions(c.small.values,data['nav'])
                        if reference:
                            np.testing.assert_allclose(list(map(float,reference(ca.tolist(),cb.tolist()))),[shares['core_share']/100,shares['sat_share']/100],atol=1e-8)
                        if abs(shares['core_dd']+shares['sat_dd']-stats['dd_pct'])>1e-7:
                            raise ValueError('drawdown attribution')
                        common=overlap(dates,c.small.values,data['nav'],assets,data['assets'])
                        risks.append(dict(**key,**shares,**common))
                        low,high=block(returns(eq)-returns(c.full))
                        vs=returns(eq)-returns(anchor)
                        lo,hi=trend51.interval(vs)
                        results.append(dict(**key,**stats,block_low=low,block_high=high,
                            delta_day1=eq.iloc[-1]-anchor.iloc[-1],vs_day1_pp=vs.mean(),day1_low=lo,day1_high=hi))
                        if era=='late':
                            for y in (2020,2022):
                                change,dd=stress(eq,y)
                                crises.append(dict(**key,year=y,change_pct=change,dd_pct=dd))
                        for m,value in eq.groupby(eq.index.to_period('M')).last().items():
                            ledger.append(dict(**key,month=str(m),equity=value))
    totals=[]
    for mode,g in pd.DataFrame(results).groupby('mode'):
        totals.append(dict(mode=mode,n=len(g),min_cagr=g.cagr_pct.min(),max_dd=g.dd_pct.max(),
            min_ex5=g.ex5.min(),cagr_ok=(g.cagr_pct>=12).sum(),dd_ok=(g.dd_pct<15).sum(),
            ex5_ok=(g.ex5>0).sum(),interval_ok=(g.low_pp>0).sum(),block_ok=(g.block_low>0).sum(),
            wins_day1=(g.delta_day1>0).sum(),passed=g.passed.sum()))
    for name,r in [('scores',results),('risk',risks),('crises',crises),('monthly',ledger),('summary',totals)]:
        trend51.write(r,out,name)


if __name__=='__main__':
    run(markets.data(Path(sys.argv[1])),Path(sys.argv[2]))
