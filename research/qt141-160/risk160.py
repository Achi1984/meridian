"""Reconcile unchanged QT121 windows and QT116 Kelly paths, offline only."""
from hashlib import sha256
from pathlib import Path
import numpy as np
import pandas as pd
from sa_re import DIGEST, NAMES, orders, simulate
from windows140 import FEES, windows
from audit120 import read, history, targets


def compare_windows():
    path=Path('daily.csv.gz')
    if sha256(path.read_bytes()).hexdigest()!=DIGEST:
        raise ValueError('TS61 mismatch')
    p=pd.read_csv(path,parse_dates=['date'])
    rows=[]
    for (era,cost,lag),g in p.groupby(['era','cost','lag']):
        prices=g.set_index('date')[NAMES]
        goals=orders(prices)
        for sample,w in windows(prices):
            row=dict(era=era,cost=cost,lag=lag,start=str(sample.index[0].date()),
                     end=str(sample.index[-1].date()),calendar=int(sample.index[0].month==1))
            for s in NAMES:
                curve,fees=simulate(sample[s],goals.loc[w.index,s],FEES[cost])
                row[s]=curve.iloc[-1]
                row[s+'_dd']=100*(1-curve/curve.cummax().clip(lower=1000)).max()
                row[s+'_vol']=100*np.sqrt(252)*curve.pct_change(fill_method=None).std(ddof=1)
                row[s+'_fees']=fees
            rows.append(row)
    result=pd.DataFrame(rows)
    previous=pd.concat([pd.read_csv('../qt121-140/windows_'+era+'.csv') for era in ['early','late']])
    check_previous(result,previous,['era','cost','lag','start','end','calendar'],['RE134','RE134_dd'])
    return result


def check_previous(new,old,key,columns):
    before,after=[d.set_index(key,verify_integrity=True).sort_index() for d in (old,new)]
    if not before.index.equals(after.index):
        raise ValueError('reference coverage changed')
    np.testing.assert_allclose(before[columns],after[columns],atol=1e-6,rtol=0)


def summary(d):
    rows=[]
    for key,g in d.groupby(['era','cost','lag']):
        for name,u in [('rolling',g),('calendar',g[g.calendar==1])]:
            delta=u.RE134-u.RE81
            rows.append(dict(zip(['era','cost','lag'],key),window=name,n=len(u),
                ahead=int((delta>0).sum()),median_usd=delta.median(),
                smaller_dd=int((u.RE134_dd<u.RE81_dd).sum()),
                vol134=u.RE134_vol.median(),vol81=u.RE81_vol.median(),
                median_abs_vol_gap=(u.RE134_vol-u.RE81_vol).abs().median(),
                fees134=u.RE134_fees.median(),fees81=u.RE81_fees.median()))
    return pd.DataFrame(rows)


def rebalance(nav,prior,w,fee):
    # Independent bisection, in contrast to QT116 fixed point iteration.
    if min(w)<0 or sum(w)>.25+1e-12 or not 0<=fee<1 or nav<=0:
        raise ValueError('invalid allocation')
    lo,hi=0.,nav
    for _ in range(55):
        mid=(lo+hi)/2
        if mid+fee*np.abs(mid*w-prior).sum()>nav:
            hi=mid
        else:
            lo=mid
    return lo*w,nav-lo


def weekly(frame,cost,lag):
    r=frame[['RE134','residual']].to_numpy(float)
    if (len(r)!=53 or not np.isfinite(r).all() or r.min()<=-1 or
        not frame.index.equals(pd.date_range('2024-01-02',periods=53,freq='7D',tz='UTC'))):
        raise ValueError('invalid weekly sample')
    fee=FEES[cost]
    records=[]
    baseline=[targets(r[:i-1])[-1] for i in range(13,len(r))]
    for method in ('joint_quarter','discounted'):
        nav=1000.
        prior=np.zeros(2)
        for i,q in enumerate(baseline,13):
            n=i-1
            w=q if method=='joint_quarter' else q*(n/(n+30))
            amount,charge=rebalance(nav,prior,w,fee)
            contribution=amount*r[i]
            prior=amount+contribution
            if i==len(r)-1:
                charge+=fee*prior.sum()
            pnl=contribution.sum()-charge
            nav+=pnl
            records.append(dict(cost=cost,lag=lag,entry=str(frame.index[i].date()),known=n,
                method=method,re134=w[0],residual=w[1],a=contribution[0],b=contribution[1],
                both=int(max(r[i])<0),paid=charge,pnl=pnl,equity=nav))
    return records


def joint():
    residual=history()['residual']
    rows=[]
    for (cost,lag),g in read('marks').groupby(['cost','lag']):
        g.index=pd.to_datetime(g.entry,utc=True)
        if not g.index.equals(residual.index):
            raise ValueError('weekly calendar mismatch')
        g['residual']=residual['net' if cost=='base' else 'stress']
        rows.extend(weekly(g,cost,lag))
    log=pd.DataFrame(rows)
    old=pd.read_csv('../qt101-120/log.csv')
    check_previous(*[x[x.method=='joint_quarter'] for x in (log,old)],
                   ['cost','lag','entry','known'],['re134','residual','equity'])
    results=[]
    for key,g in log.groupby(['cost','lag','method']):
        overlap=g[g.both==1]
        results.append(dict(zip(['cost','lag','method'],key),weeks=len(g),end_usd=g.equity.iloc[-1],
            dd_pct=100*(1-g.equity/g.equity.cummax().clip(lower=1000)).max(),
            re134_usd=g.a.sum(),residual_usd=g.b.sum(),fees_usd=g.paid.sum(),
            both_weeks=len(overlap),both_net_usd=overlap.pnl.sum(),both_re134=overlap.a.sum(),
            both_residual=overlap.b.sum(),worst_usd=g.pnl.min(),worst_entry=g.loc[g.pnl.idxmin(),'entry']))
    return pd.DataFrame(results),log


def save(name,d):
    d.to_csv(name+'.csv',index=False,float_format='%.9g')


if __name__=='__main__':
    data=compare_windows()
    save('risk',summary(data))
    for era,g in data.groupby('era'):
        save('risk_'+era,g)
    stats,trace=joint()
    save('joint',stats)
    for cost,g in trace.groupby('cost'):
        save('joint_'+cost,g)
