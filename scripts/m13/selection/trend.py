"""Offline cross-section of #2329 events. No order placement or portfolio sizing."""
import hashlib
from pathlib import Path
import sys
import pandas as pd
import numpy as np


def signals(prior):
    """31 daily opens from D-31 through D-1. Compare sums to avoid rounding means."""
    if len(prior) != 31 or not np.isfinite(prior).all() or min(prior) <= 0:
        raise ValueError('incomplete history')
    return prior[-1] > prior[0], sum(prior[-10:])*3 > sum(prior[-30:])


def concentration(pnl, weeks):
    grouped = pnl.groupby(weeks).sum()
    pos = grouped.clip(lower=0)
    top = pos.nlargest(5).sum()
    return top, 100*top/pos.sum() if pos.sum() else np.nan, grouped.sum()-top


def run(root):
    root = Path(root)
    src = root / 'events2329.csv'
    if hashlib.sha256(src.read_bytes()).hexdigest() != '5c1a8b49b70f71f014799a6bea9c7f65f285762ae90393dbec16f37b91a9500c':
        raise ValueError('event file differs from #2329')
    e = pd.read_csv(src, parse_dates=['day'])
    assert not e.duplicated(['coin','day']).any()
    assert e.day.max()+pd.Timedelta(days=5) < pd.Timestamp('2026-12-01')
    valid = e.dropna(subset=['long','short','cost','paid'])
    assert np.allclose(valid.long+valid.short, -2*valid.cost, rtol=0, atol=2.1e-6)
    phases, profiles = [], []
    for age, group in e.groupby('age'):
        for side in ['long','short']:
            for phase, part in [('all',group), *group.groupby('phase')]:
                x = part.dropna(subset=[side])
                p = x[side]
                phases.append(dict(age=age,phase=phase,side=side,n=len(p),missing=len(part)-len(p),
                                   mean=p.mean(),median=p.median(),hit_pct=(p>0).mean()*100,
                                   net=p.sum(),double=(p-x.cost).sum()))
                for label, selected in [('win',x[p>0]),('loss',x[p<0])]:
                    row = dict(age=age,phase=phase,side=side,outcome=label,n=len(selected))
                    for f in ['volM','oi','fundingBP','depth']:
                        row[f+'_n'] = selected[f].count()
                        row[f] = selected[f].median() if row[f+'_n'] else np.nan
                    profiles.append(row)
    data = pd.concat([pd.read_csv(root/f'days{i}.csv',header=None,usecols=[0,1,2,4],
                                 names=['coin','day','open','volume']) for i in range(8)])
    data = data[(data.day < '2026-12-01') & (data.volume > 0)].copy()
    data.day = pd.to_datetime(data.day)
    data.open = pd.to_numeric(data.open)
    opens = data.set_index(['coin','day'], verify_integrity=True).open.to_dict()
    cohort = valid[valid.age==60].copy()
    flags = [signals([opens[r.coin,r.day-pd.Timedelta(days=i)] for i in range(31,0,-1)])
             for r in cohort.itertuples()]
    weeks = cohort.day-pd.to_timedelta(cohort.day.dt.weekday,unit='D')
    trend = []
    for model, long in [('long',np.ones(len(cohort),bool)), ('short',np.zeros(len(cohort),bool)),
                        ('momentum30',np.array(flags)[:,0]), ('sma10_30',np.array(flags)[:,1])]:
        p = cohort.long.where(long,cohort.short)
        z = p-cohort.cost
        top,pct,ex5 = concentration(p,weeks)
        trend.append(dict(model=model,n=len(p),long_n=int(long.sum()),weeks=weeks.nunique(),
                          net=p.sum(),mean=p.mean(),hit_pct=100*(p>0).mean(),median=p.median(),
                          p05=p.quantile(.05),p95=p.quantile(.95),worst=p.min(),best=p.max(),
                          top5=top,top5_pct=pct,ex5=ex5,double=z.sum(),stress=concentration(z,weeks)[2]))
    for name,rows in [('phases',phases),('profiles',profiles),('trend',trend)]:
        pd.DataFrame(rows).to_csv(name+'.csv',index=False,float_format='%.6f')


if __name__ == '__main__':
    run(Path(sys.argv[1]))
