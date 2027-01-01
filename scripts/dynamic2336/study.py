"""Reproduce the fixed #2336 comparison from the archived ledger."""
import numpy as np
import pandas as pd

def boot(w,block):
    a,b={'early':('2021-11-29','2023-12-31'),'late':('2024-01-01','2026-11-30'),
         'full':('2021-11-29','2026-11-30')}[block]
    grid=pd.date_range(a,b,freq='W-MON')
    assert set(w.index)<=set(grid)
    values=w.reindex(grid,fill_value=0).to_numpy()
    n=len(values)
    i=np.random.default_rng(2336).integers(n,size=(10000,(n+3)//4,1))
    sample=values[(i+np.arange(4))%n].reshape(10000,-1)[:,:n]
    return np.quantile(sample.mean(1),[.025,.975])

def summary(a):
    assert not a.duplicated(['coin','day','rule']).any()
    assert a.groupby(['coin','day']).size().eq(8).all() and a.rule.nunique()==8
    assert a.day.max()<'2026-11-26' and (a.alt+a.eth<=100.000001).all()
    a['week']=pd.to_datetime(a.day).dt.to_period('W-SUN').dt.start_time
    a['double']=a.net-a.cost
    a['block']=np.where(a.day<'2024','early','late')
    rows=[]
    for block,b in [('full',a),*a.groupby('block')]:
        ref=b[b.rule=='hold'].groupby('week').net.sum()
        for rule,r in b.groupby('rule'):
            w=r.groupby('week')[['net','double']].sum()
            delta=w.net-ref
            lo,hi=boot(delta,block)
            rows.append(dict(block=block,rule=rule,n=(r.alt>0).sum(),wins=(r.net>0).sum(),
                gross_budget=r.alt.sum()+r.eth.sum(),net=r.net.sum(),worst=r.net.min(),
                double=r.double.sum(),stress=w.double.sum()-w.double.clip(lower=0).nlargest(5).sum(),
                delta=delta.sum(),lo=lo,hi=hi))
    s=pd.DataFrame(rows)
    for rule,v in s.groupby('rule'):
        blocks=v[v.block!='full']
        s.loc[v.index,'pass_gate']=bool((blocks.n>=50).all() and (blocks.delta>0).all()
            and (blocks.stress>0).all() and v[v.block=='full'].lo.iloc[0]>0)
    return s

if __name__=='__main__':
    a=pd.read_csv('ledger.csv')
    summary(a).to_csv('summary.csv',index=False,float_format='%.6f')
