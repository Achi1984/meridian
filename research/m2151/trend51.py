"""M21.51–70. All decisions use data through the lagged observation only."""
import sys
from pathlib import Path
import numpy as np
import pandas as pd
import markets

NAMES=markets.ASSETS
METHODS=('strength','efficiency','movement')


def signal(p):
    if p.shape!=(21,4) or not np.isfinite(p).all() or p.min()<=0:
        raise ValueError('incomplete panel')
    ratios=p[1:]/p[:-1]
    logs=np.log(ratios)
    length=np.abs(logs).sum(axis=0)
    eff=np.divide(logs.sum(axis=0),length,out=np.zeros(4),where=length>0)
    return dict(strength=p[-1]/p[0]-1,efficiency=np.clip(eff,-1,1),
                vol=np.std(ratios-1,axis=0,ddof=1)*np.sqrt(252),
                movement=np.abs(ratios-1).mean(axis=0)/np.array([.002,.0034,.0034,.0034]))


def decision(p,i,lag):
    if i<20+lag or lag not in (2,3) or i>=len(p):
        raise ValueError('date')
    return signal(p[i-lag-20:i-lag+1])


def months(panel,era):
    a,b=markets.ERAS[era]
    for _,g in panel.loc[a:b].groupby(pd.Grouper(freq='MS')):
        yield panel.index.get_loc(g.index[0]),panel.index.get_loc(g.index[-1])


def interval(delta):
    samples=np.random.default_rng(2151).choice(delta,size=(10000,len(delta)))
    return np.percentile(samples.mean(axis=1),[2.5,97.5])


def write(rows,out,name):
    pd.DataFrame(rows).to_csv(out/(name+'.csv'),index=False,float_format='%.9f')


def run(panel,out):
    log,spread=[],[]
    for era in markets.ERAS:
        for lag in (2,3):
            for i,j in months(panel,era):
                s=decision(panel.values,i,lag)
                fwd=100*(panel.values[j]/panel.values[i]-1)
                key=dict(era=era,lag=lag,asof=panel.index[i-lag].date(),entry=panel.index[i].date(),end=panel.index[j].date())
                for k,asset in enumerate(NAMES):
                    log.append(dict(**key,asset=asset,**{n:v[k] for n,v in s.items()},forward_pct=fwd[k]))
                for method in METHODS:
                    top=s[method].argmax()
                    weak=s[method].argmin()
                    spread.append(dict(**key,method=method,leader=NAMES[top],weak=NAMES[weak],
                        best_pct=fwd[top],weak_pct=fwd[weak],equal_pct=fwd.mean(),vs_equal=fwd[top]-fwd.mean(),
                        vs_weak=fwd[top]-fwd[weak],positive=bool(s[method][top]>0)))
    write(log,out,'observations')
    write(spread,out,'selections')
    trend,ranks=[],[]
    for (era,lag,asset),g in pd.DataFrame(log).groupby(['era','lag','asset']):
        row=dict(era=era,lag=lag,asset=asset)
        for tag,part in [('positive',g[g.efficiency>0]),('other',g[g.efficiency<=0])]:
            row[tag+'_n']=len(part)
            row[tag+'_mean_pct']=part.forward_pct.mean()
            row[tag+'_win_pct']=100*(part.forward_pct>0).mean()
        trend.append(dict(**row,gap_pp=row['positive_mean_pct']-row['other_mean_pct']))
    for (era,lag,method),g in pd.DataFrame(spread).groupby(['era','lag','method']):
        lo,hi=interval(g.vs_equal.values)
        ranks.append(dict(era=era,lag=lag,method=method,n=len(g),top_pct=g.best_pct.mean(),
            weak_pct=g.weak_pct.mean(),equal_pct=g.equal_pct.mean(),spread_pp=g.vs_weak.mean(),
            advantage_pp=g.vs_equal.mean(),low_pp=lo,high_pp=hi,beat_pct=100*(g.vs_equal>0).mean(),
            **{asset:int((g.leader==asset).sum()) for asset in NAMES}))
    write(trend,out,'trend')
    write(ranks,out,'strength')


if __name__=='__main__':
    run(markets.data(Path(sys.argv[1])),Path(sys.argv[2]))
