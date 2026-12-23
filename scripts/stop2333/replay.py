"""Paired, fixed notional study #2333. No trading connections."""
import numpy as np
import pandas as pd

def pnl(x,y,funding,bp):
    return 100*(1-y/x)+funding-bp*.01*(1+y/x)

def price(x,o,h,n):
    return max(1.1*x,o,n),max(h,n)

def load():
    a=pd.concat([pd.read_csv(f'cases{i}.csv') for i in range(2)],ignore_index=True)
    assert len(a)==550 and not a.duplicated(['coin','day']).any()
    assert a.day.max()<'2026-11-26'
    a=a[a.error.isna()].copy()
    a['hit']=a.m.notna()
    a['block']=np.where(a.day<'2024','early','late')
    a['week']=pd.to_datetime(a.day).dt.to_period('W-SUN').dt.start_time
    a['volume']=a.volM>=10
    a['book']=a.depth>=50000
    a['both']=a.volume & a.book
    a['all']=True
    a['fill']=a.y
    a['high']=a.y
    for i,r in a[a.hit].iterrows():
        assert 0<=r.m<7200 and r.h>=1.1*r.x-1e-10 and min(r.o,r.n)>0
        a.loc[i,['fill','high']]=price(r.x,r.o,r.h,r.n)
    for bp in (10,20):
        a[f'hold{bp}']=pnl(a.x,a.y,a.total,bp)
        a[f'stop{bp}']=pnl(a.x,a['fill'],a.earned,bp)
        a[f'high{bp}']=pnl(a.x,a.high,a.earned,bp)
    assert np.max(abs(a.hold10-a.short))<1e-6
    assert (a.high10<=a.stop10+1e-8).all()
    return a

def ci(w,block):
    start,end={'early':('2021-11-29','2023-12-31'),'late':('2024-01-01','2026-11-30'),
               'full':('2021-11-29','2026-11-30')}[block]
    grid=pd.date_range(start,end,freq='W-MON')
    assert set(w.index)<=set(grid)
    y=w.reindex(grid,fill_value=0).to_numpy()
    n=len(y)
    i=np.random.default_rng(2333).integers(n,size=(10000,(n+3)//4,1))
    sample=y[(i+np.arange(4))%n].reshape(10000,-1)[:,:n]
    return np.quantile(sample.mean(1),[.025,.975])

def trim(w):
    return w.sum()-w.clip(lower=0).nlargest(5).sum()

def study(a):
    rows=[]
    for block,t in [('full',a),*a.groupby('block')]:
        for rule in ['all','volume','book','both']:
            z=t[t[rule]]
            for mode in ['hold','stop','high']:
                y=z[mode+'10']
                w=y.groupby(z.week).sum()
                v=z[mode+'20'].groupby(z.week).sum()
                delta=w.sub(t.groupby('week').hold10.sum(),fill_value=0)
                lo,hi=ci(delta,block)
                rows.append(dict(block=block,rule=rule,mode=mode,n=len(z),wins=(y>0).sum(),
                    net=y.sum(),worst=y.min(),ex5=trim(w),double=v.sum(),stress=trim(v),
                    vs_base=delta.sum(),lo=lo,hi=hi))
    return pd.DataFrame(rows)

def diagnostics(a):
    out=[]
    for k in ['block','phase','volume','book','both']:
        for label,t in a.groupby(k):
            hits=t[t.hit]
            out.append(dict(key=k,label=label,n=len(t),hits=len(hits),
                winners_lost=((hits.hold10>0)&(hits.stop10<=0)).sum(),
                improved=(hits.stop10>hits.hold10).sum(),
                saved=(hits.stop10-hits.hold10).clip(lower=0).sum(),
                sacrificed=(hits.hold10-hits.stop10).clip(lower=0).sum(),
                hold=t.hold10.sum(),stop=t.stop10.sum(),oi=t.oi.median(),funding=t.fundingBP.median()))
    return pd.DataFrame(out)

if __name__=='__main__':
    a=load()
    study(a).to_csv('results.csv',index=False,float_format='%.6f')
    diagnostics(a).to_csv('diagnostics.csv',index=False,float_format='%.6f')
