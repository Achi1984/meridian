"""Cluster fixed 100 USDT notional events by entry week. Not a margin simulation."""
import pandas as pd
from study2329 import boot

def stress(e):
    results=[]
    e=e.copy()
    d=pd.to_datetime(e.day)
    e['week']=(d-pd.to_timedelta(d.dt.weekday,unit='d')).dt.strftime('%Y-%m-%d')
    for age,t in e.groupby('age'):
        for block,start,end in [('early','2021-11-29','2023-12-31'),('late','2024-01-01','2026-11-30'),('all','2021-11-29','2026-11-30')]:
            a=t if block=='all' else t[t.block==block]
            for side in ['long','short']:
                valid=a.dropna(subset=[side])
                w=valid.groupby('week')[side].sum()
                z=(valid[side]-valid.cost).groupby(valid.week).sum()
                bad=set(a.week)-set(w.index)
                lo,hi=boot(w,start,end,bad)
                pos=w.clip(lower=0)
                results.append(dict(age=age,block=block,side=side,n=len(valid),weeks=len(w),
                    net=w.sum(),top5=100*pos.nlargest(5).sum()/pos.sum(),
                    ex5=w.sum()-pos.nlargest(5).sum(),stress=z.sum()-z.clip(lower=0).nlargest(5).sum(),
                    lo=lo,hi=hi,partial=len(set(a[a[side].isna()].week)&set(w.index))))
    return pd.DataFrame(results)

if __name__=='__main__':
    stress(pd.read_csv('events2329.csv')).to_csv('stress2329.csv',index=False,float_format='%.6f')
