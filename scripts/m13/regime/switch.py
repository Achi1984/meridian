"""M13.18. Historical matched diagnostics only. No account interface."""
from pathlib import Path
import sys
import hashlib
import pandas as pd
import numpy as np

HASH='5c1a8b49b70f71f014799a6bea9c7f65f285762ae90393dbec16f37b91a9500c'
CUT=pd.Timestamp('2024-01-01')
HOLD=pd.Timedelta(days=5)


def groups(start,end,phase):
    return [('full',start.notna()),('early',end<CUT),('late',start>=CUT)]+[
        (name,phase==name) for name in ['down','flat','up']]


def stats(legs):
    # Each leg is attributed to its own actual entry Monday, including day 90.
    x=pd.concat(legs,ignore_index=True)
    byweek=x.groupby(x.day-pd.to_timedelta(x.day.dt.weekday,unit='D')).double.sum()
    return dict(n=len(legs[0]),net=x.net.sum(),double=x.double.sum(),
                stress=byweek.sum()-byweek.clip(lower=0).nlargest(5).sum(),
                weeks=len(byweek))


def leg(rows,side):
    return pd.DataFrame(dict(day=rows.day,net=rows[side],double=rows[side]-rows.cost))


def run(root):
    src=Path(root)/'events2329.csv'
    if hashlib.sha256(src.read_bytes()).hexdigest()!=HASH:
        raise ValueError('unexpected #2329 archive')
    e=pd.read_csv(src,parse_dates=['day'])
    assert (e.day+HOLD<pd.Timestamp('2026-12-01')).all()
    data={}
    for age in [60,90]:
        a=e[e.age==age].set_index('coin',verify_integrity=True)
        v=a.dropna(subset=['long','short','paid','cost'])
        assert np.allclose(v.long,v.longRaw-v.paid,atol=1.1e-6,rtol=0)
        assert np.allclose(v.short,v.shortRaw+v.paid,atol=1.1e-6,rtol=0)
        data[age]=v
    paired=data[60].index.intersection(data[90].index)
    x,y=[data[i].loc[paired] for i in [60,90]]
    assert ((y.day-x.day)==pd.Timedelta(days=30)).all()
    rows=[]
    for age,v in data.items():
        for sample,a in [('available',v),('paired',v.loc[paired])]:
            for group,mask in groups(a.day,a.day+HOLD,a.phase):
                for side in ['short','long']:
                    rows.append(dict(age=age,sample=sample,group=group,side=side,
                                     **stats([leg(a[mask],side)])))
    report=[]
    for group,mask in groups(x.day,y.day+HOLD,x.phase):
        a,b=x[mask],y[mask]
        first=leg(a,'short')
        base=stats([first,leg(b,'short')])
        switch=stats([first,leg(b,'long')])
        delta=b.long-b.short
        assert np.isclose(switch['double']-base['double'],delta.sum())
        report.append(dict(group=group,**switch,twice_short=base['net'],
                           twice_double=base['double'],twice_stress=base['stress'],
                           delta=delta.sum(),median_delta=delta.median(),
                           switch_better_pct=(delta>0).mean()*100))
    for name,r in [('switch_legs',rows),('switch_pairs',report)]:
        pd.DataFrame(r).to_csv(name+'.csv',index=False,float_format='%.6f')


if __name__=='__main__':
    run(sys.argv[1])
