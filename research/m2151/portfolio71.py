"""M21.71–100. Cash is separate from target notionals. No transfers."""
import sys
from pathlib import Path
import numpy as np
import pandas as pd
import markets,trend51
from copilot31 import fees as independent_fee

MODELS=('equal','movement','strength','efficiency','budget')


def weights(s,model):
    if model=='equal':
        return np.full(4,.25)
    if model not in MODELS:
        raise ValueError('model')
    scores=s['efficiency' if model=='budget' else model]
    j=int(scores.argmax())
    w=np.zeros(4)
    if model in ('efficiency','budget') and scores[j]<=0:
        return w
    w[j]=1.
    if model=='budget':
        vol=s['vol'][j]
        w[j]=min(1.,.1/vol) if vol>0 and np.isfinite(vol) else 0.
    return w


def settle(before,cash,w,mult):
    if w.min()<0 or w.sum()>1+1e-12:
        raise ValueError('leverage')
    total=before.sum()+cash
    post=total
    for _ in range(32):
        fee=markets.fees(before,post*w,mult)
        post=total-fee
    after=post*w
    remaining=post-after.sum()
    if post<=0 or remaining< -1e-8 or abs(independent_fee(before.tolist(),after.tolist(),mult)-fee)>1e-8:
        raise ValueError('accounting')
    return after,max(0.,remaining),fee


def simulate(p,era,lag,mult,model,start):
    a,b=markets.ERAS[era]
    dates=p.loc[a:b].index
    idx=p.index.get_indexer(dates)
    px=p.to_numpy()
    opening={i for i,_ in trend51.months(p,era)}
    values=[]
    events=[]
    shares=np.zeros(4)
    cash=start
    for i in idx:
        current=shares*px[i]
        if i in opening or i==idx[-1]:
            close=i==idx[-1]
            w=np.zeros(4) if close else weights(trend51.decision(px,i,lag),model)
            current,cash,fee=settle(current,cash,w,mult)
            shares=current/px[i]
            events.append(dict(date=p.index[i].date(),start=start,fee=fee,cash=cash,
                               **dict(zip(markets.ASSETS,current))))
        values.append(current.sum()+cash)
    return pd.Series(values,index=dates),events


def summary(eq,ref):
    months=eq.groupby(eq.index.to_period('M')).last().values
    base=ref.groupby(ref.index.to_period('M')).last().values
    def changes(v):
        return np.diff(np.r_[1000,v])/np.r_[1000,v[:-1]]
    delta=100*(changes(months)-changes(base))
    lo,hi=trend51.interval(delta)
    n=len(months)
    net=months[-1]-1000
    stress=net-sum(sorted((x for x in np.diff(np.r_[1000,months]) if x>0),reverse=True)[:5])
    cagr=100*((months[-1]/1000)**(12/n)-1)
    dd=markets.dd(np.r_[1000,eq.values])
    return dict(months=n,net=net,cagr_pct=cagr,dd_pct=dd,ex5=stress,mean_pp=delta.mean(),
                low_pp=lo,high_pp=hi,passed=cagr>=12 and dd<15 and stress>0 and lo>0)


def crisis(eq,a,b):
    v=np.r_[eq.loc[eq.index<a].iloc[-1],eq.loc[a:b].values]
    return dict(change_pct=100*(v[-1]/v[0]-1),dd_pct=markets.dd(v))


def run(p,out):
    core=pd.read_csv(out/'core.csv',parse_dates=['date'])
    baseline=pd.read_csv(Path(markets.__file__).with_name('scores.csv'))
    stats,stress,orders,ledger=[],[],[],[]
    for era in markets.ERAS:
        for lag in (2,3):
            for mult in (1,2):
                key=dict(era=era,lag=lag,mult=mult)
                curves={}
                for model in (*MODELS,'satellite'):
                    eq,events=simulate(p,era,lag,mult,'budget' if model=='satellite' else model,
                                       400 if model=='satellite' else 1000)
                    curves[model]=eq
                    orders.extend(dict(**key,model=model,**r) for r in events)
                ref=baseline.query('era==@era and lag==@lag and mult==@mult').iloc[0]
                if abs(curves['equal'].iloc[-1]-1000-ref.equal_net)>1e-6:
                    raise ValueError('equal control')
                c=core.query('era==@era and lag==@lag and mult==@mult').set_index('date')
                if c.index.has_duplicates or len(c.index.difference(eq.index))>1:
                    raise ValueError('core dates')
                c=c.loc[eq.index]
                if not np.isfinite(c[['full','small']]).all().all():
                    raise ValueError('core')
                curves['RE134']=c.full
                curves['core_cash']=c.small+400
                curves['mix']=c.small+curves.pop('satellite')
                for model,curve in curves.items():
                    control='equal' if model in MODELS else 'RE134'
                    stats.append(dict(**key,model=model,control=control,**summary(curve,curves[control])))
                    if era=='late':
                        for a,b in [('2020-01-01','2020-03-31'),('2022-01-01','2022-12-31')]:
                            if a=='2020-01-01':
                                v=np.r_[1000.,curve.loc[a:b].values]
                                metrics=dict(change_pct=100*(v[-1]/1000-1),dd_pct=markets.dd(v))
                            else:
                                metrics=crisis(curve,a,b)
                            stress.append(dict(**key,model=model,begin=a,end=b,**metrics))
                for d,row in pd.DataFrame(curves).groupby(eq.index.to_period('M')).last().iterrows():
                    ledger.append(dict(**key,month=str(d),**row.to_dict()))
    for name,rows in [('scores',stats),('crisis',stress),('ledger',ledger),('orders',orders)]:
        trend51.write(rows,out,name)


if __name__=='__main__':
    run(markets.data(Path(sys.argv[1])),Path(sys.argv[2]))
