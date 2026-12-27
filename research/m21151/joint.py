"""M21.151–200. One monthly decision on prior observations. No live interfaces."""
from pathlib import Path
from hashlib import sha256
from itertools import product
import sys
import numpy as np
import pandas as pd
import markets,portfolio71,timing,risk,trend51

MODELS=('base','cap','share','joint','corr','base_yield','joint_yield')
KEY=['era','mult','signal_lag','core_open','model']


def rates(root,index):
    source=root/'rates.csv'
    if sha256(source.read_bytes()).hexdigest()!='ad1fe01f82d2368dd57b164cf0f41d895aa1ae43a2dd789d53507cd5f7b92703':
        raise ValueError('rate archive')
    raw=pd.read_csv(source,index_col=0,parse_dates=True).loc[:markets.END,'DGS3MO'].dropna()
    return raw.reindex(index,method='ffill',tolerance=pd.Timedelta(days=7)).shift(2).sub(.5).clip(lower=0)/36500


def share(a,b):
    if len(a)!=len(b) or len(a)>20:
        raise ValueError('length')
    if len(a)<20:
        return None
    x=a+b
    y=x-x.mean()
    var=y@y
    return float((b-b.mean())@y/var) if var>0 else None


def target(model,w,c,s,h,part,rho):
    rule=model.removesuffix('_yield')
    if rule not in ('base','share','cap','joint','corr') or not (0<=h<=c+1e-8 and s>0 and 0<=w<=1):
        raise ValueError('target')
    factor=1.
    if rule in ('share','joint') and part is not None and part>.4:
        factor=.5
    if rule=='corr' and h>1e-8 and rho is not None:
        factor=1-np.clip(rho,0,1)
    reduced=w*factor
    if rule in ('cap','joint','corr'):
        return reduced,min(reduced,max(0,(.4*(c+s)-h)/s))
    return reduced,reduced


def simulate(frame,plan,c,a,interest,mult,model,audit=None):
    px=frame.to_numpy()
    dates=frame.index
    n=len(frame)
    holdings=np.zeros((n,4))
    cash=400.
    units=np.zeros(4)
    nav=np.empty(n)
    ca,cb=np.empty(n),np.empty(n)
    paid=earned=0.
    log=[]
    for i,price in enumerate(px):
        prev=c[i-1] if i else 600.
        old=nav[i-1] if i else 400.
        if i and model.endswith('_yield'):
            amount=cash*interest[i]*(dates[i]-dates[i-1]).days
            cash+=amount
            earned+=amount
        if i in plan:
            w=plan[i]
            j=int(w.argmax())
            h=a[i-1,j] if i and w[j]>0 else 0.
            start=max(0,i-20)
            part=share(ca[start:i],cb[start:i])
            rho=None
            if i>=21 and h>1e-8:
                z=c[i-20:i]/c[i-21:i-1]-1
                r=px[i-20:i,j]/px[i-21:i-1,j]-1
                if z.std()>0 and r.std()>0:
                    rho=float(np.corrcoef(z,r)[0,1])
            reduced,size=target(model,w[j],prev,old,h,part,rho)
            if audit:
                audit(model,ca[start:i],cb[start:i],w[j],prev,old,h,reduced,size)
            goal=np.zeros(4)
            goal[j]=size
            before=units*price
            new,cash,fee=portfolio71.settle(before,cash,goal,mult)
            paid+=fee
            units=new/price
            log.append(dict(date=dates[i].date(),market=timing.label(w),raw=w[j],reduced=reduced,
                target=size,prior_share=part,correlation=rho,scale_cut=reduced<w[j]-1e-10,
                cap_cut=size<reduced-1e-10,invested=new.sum(),cash=cash,fee=fee,
                prior_combined=(h+size*old)/(prev+old)))
        if i==n-1:
            _,cash,fee=portfolio71.settle(units*price,cash,np.zeros(4),mult)
            paid+=fee
            units[:]=0
        holdings[i]=units*price
        nav[i]=holdings[i].sum()+cash
        ca[i]=(c[i]-prev)/(prev+old)
        cb[i]=(nav[i]-old)/(prev+old)
    if not np.isfinite(nav).all() or nav.min()<=0:
        raise ValueError('wealth')
    return nav,holdings,paid,earned,pd.DataFrame(log)


def run(root,out,audit=None):
    p=markets.data(root)
    rate=rates(root,p.index)
    core,expo=[pd.read_csv(out/name,parse_dates=['date']).set_index(['era','mult','lag','date'])
               for name in ('core.csv','exposure.csv')]
    results,crises,daily,logs=[],[],[],[]
    for era,(start,end) in markets.ERAS.items():
        frame=p.loc[start:end]
        plans=timing.plans(p,era)
        interest=rate.loc[frame.index].values
        if not np.isfinite(interest).all():
            raise ValueError('rate gap')
        for mult,lag,op in product((1,2),(2,3),(1,2)):
            ix=(era,mult,op+1)
            ref=core.loc[ix].loc[frame.index]
            c=ref.small.values
            a=expo.loc[ix].loc[frame.index,timing.NAMES].values
            refs={}
            for model in MODELS:
                key=dict(zip(KEY,(era,mult,lag,op,model)))
                sat,b,cost,earned,log=simulate(frame,plans[lag],c,a,interest,mult,model,audit)
                eq=ref.small+sat
                if model.startswith('base'):
                    refs[model]=eq
                compare=refs['base_yield' if model.endswith('_yield') else 'base']
                stats=portfolio71.summary(eq,ref.full)
                low,hi=risk.block(risk.returns(eq)-risk.returns(ref.full))
                delta=risk.returns(eq)-risk.returns(compare)
                lo2,hi2=risk.block(delta)
                _,_,contrib=risk.contributions(c,sat)
                common=risk.overlap(frame.index,c,sat,a,b)
                peak=((a+b)/(c+sat)[:,None]).max(axis=1)
                bad=peak>.4+1e-10
                dates=frame.index.isin(pd.to_datetime(log.date))
                if model in ('cap','joint','corr','joint_yield') and log.prior_combined.max()>.4+1e-10:
                    raise ValueError('monthly cap')
                results.append(dict(**key,**stats,**contrib,**common,over_days=int(bad.sum()),
                    over_pct=100*bad.mean(),over_rebalance=int((bad&dates).sum()),sat_cost=cost,
                    sat_income=earned,avg_cash_pct=100*np.mean(1-b.sum(axis=1)/sat),
                    scale_cuts=log.scale_cut.sum(),cap_cuts=log.cap_cut.sum(),
                    block_low=low,block_high=hi,delta_base=eq.iloc[-1]-compare.iloc[-1],
                    base_low=lo2,base_high=hi2))
                daily.append(pd.DataFrame(dict(**key,date=frame.index,core=c,sat=sat,full=ref.full.values,peak=peak)))
                logs.append(log.assign(**key))
                if era=='late':
                    for year in (2020,2022):
                        move,dd=risk.stress(eq,year)
                        crises.append(dict(**key,year=year,change_pct=move,dd_pct=dd))
    totals=[]
    for model,g in pd.DataFrame(results).groupby('model',sort=False):
        totals.append(dict(model=model,n=len(g),min_cagr=g.cagr_pct.min(),max_dd=g.dd_pct.max(),
            peak=g.peak_pct.max(),max_over_pct=g.over_pct.max(),min_ex5=g.ex5.min(),
            cagr_ok=(g.cagr_pct>=12).sum(),dd_ok=(g.dd_pct<15).sum(),stress_ok=(g.ex5>0).sum(),
            interval_ok=(g.low_pp>0).sum(),block_ok=(g.block_low>0).sum(),wins_base=(g.delta_base>0).sum(),
            passed=g.passed.sum()))
    for name,rows in [('scores',results),('crises',crises),('summary',totals)]:
        trend51.write(rows,out,name)
    pd.concat(daily).to_csv(out/'daily.csv',index=False)
    pd.concat(logs).to_csv(out/'decisions.csv',index=False)


if __name__=='__main__':
    run(*map(Path,sys.argv[1:]))
