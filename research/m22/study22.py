"""M22.01–10, 31–50. Fixed plans and no transfers between sleeves."""
from pathlib import Path
from itertools import product
import sys
import pandas as pd
import numpy as np
import markets,portfolio71,timing,risk,trend51,check

KEY=['era','mult','signal_lag','core_open','model']


def limit(core,sat,holding,planned,target):
    if not (0<=holding<=core and 0<=planned<=core and sat>0 and 0<=target<=1
            and np.isfinite([core,sat,holding,planned,target]).all()):
        raise ValueError('invalid position')
    space=.4*(core+sat)-max(holding,planned)
    return min(target,max(0.,space/sat))


def replay(frame,plan,c,a,orders,mult,model,audit):
    n=len(frame)
    units=np.zeros(4)
    cash=400.
    nav=np.empty(n)
    holdings=np.zeros_like(frame.values)
    log=[]
    for i,price in enumerate(frame.values):
        if i in plan:
            w=plan[i]
            j=int(w.argmax())
            old=nav[i-1] if i else 400.
            prev=c[i-1] if i else 600.
            h=a[i-1,j] if i and w[j] else 0.
            order=orders.loc[frame.index[i]]
            future=(order.btc if j==0 else order.etf*prev) if w[j] else 0.
            plain=limit(prev,old,h,0.,w[j])
            reserved=limit(prev,old,h,future,w[j])
            if audit and model=='reserve':
                audit('limit',reserved,prev,old,h,future,w[j])
            size={'base':w[j],'cap':plain,'reserve':reserved}[model]
            goal=np.zeros(4)
            goal[j]=size
            new,cash,fee=portfolio71.settle(units*price,cash,goal,mult)
            units=new/price
            log.append(dict(date=frame.index[i].date(),market=timing.label(w),prior_core=prev,
                prior_sat=old,holding=h,planned=future,raw=w[j],cap=plain,target=size,
                extra_cut=size<plain-1e-10,invested=new.sum(),fee=fee))
        if i==n-1:
            _,cash,_=portfolio71.settle(units*price,cash,np.zeros(4),mult)
            units[:]=0
        holdings[i]=units*price
        nav[i]=holdings[i].sum()+cash
    return nav,holdings,pd.DataFrame(log)


def run(root,out,audit=None):
    panel=markets.data(root)
    core,expo=[pd.read_csv(out/name,parse_dates=['date']).set_index(['era','mult','lag','date'])
               for name in ('core.csv','exposure.csv')]
    orders=pd.read_csv(out/'orders.csv',parse_dates=['date']).set_index(['era','date'],verify_integrity=True)
    prior=pd.read_csv(Path(__file__).resolve().parents[1]/'m21151/scores.csv').set_index(KEY)
    results,crises,logs=[],[],[]
    for era,(start,end) in markets.ERAS.items():
        frame=panel.loc[start:end]
        plans=timing.plans(panel,era)
        if list(orders.loc[era].index)!=list(frame.index[list(plans[2])]):
            raise ValueError('schedule mismatch')
        for mult,lag in product((1,2),(2,3)):
            solo,_=portfolio71.simulate(panel,era,lag,mult,'budget',1000.)
            for op in (1,2):
                ix=(era,mult,op+1)
                ref=core.loc[ix].loc[frame.index]
                c=ref.small.values
                a=expo.loc[ix].loc[frame.index,timing.NAMES].values
                controls=dict(RE134=ref.full,core_cash=ref.small+400,satellite=solo)
                key=dict(zip(KEY,(era,mult,lag,op)))
                for model in ('base','cap','reserve',*controls):
                    extra={}
                    if model in controls:
                        eq=controls[model]
                    else:
                        sat,b,log=replay(frame,plans[lag],c,a,orders.loc[era],mult,model,audit)
                        eq=ref.small+sat
                        _,_,parts=risk.contributions(c,sat)
                        x,y=[np.diff(v)/v[:-1] for v in (np.r_[600.,c],np.r_[400.,sat])]
                        rho=np.corrcoef(x,y)[0,1]
                        if audit:
                            audit('corr',rho,x.tolist(),y.tolist())
                        peaks=((a+b)/eq.values[:,None]).max(axis=1)
                        bad=peaks>.4+1e-10
                        common=risk.overlap(frame.index,c,sat,a,b)
                        extra=dict(**parts,**common,rho=rho,over_days=bad.sum(),
                            on_reset=bad[list(plans[lag])].sum(),initial_pct=peaks[0]*100,
                            first_month_peak=100*max(peaks[:list(plans[lag])[1]]),
                            extra_cuts=log.extra_cut.sum())
                        if model=='reserve':
                            logs.append(log[log.extra_cut].assign(**key))
                    stats=portfolio71.summary(eq,ref.full)
                    lo,hi=risk.block(risk.returns(eq)-risk.returns(ref.full))
                    if model=='base':
                        anchor=eq
                    if model=='cap':
                        cap=eq
                    dl,dh=risk.block(risk.returns(eq)-risk.returns(anchor))
                    row=dict(**key,model=model,**stats,block_low=lo,block_high=hi,**extra,
                        vs_base=eq.iloc[-1]-anchor.iloc[-1],vs_low=dl,vs_high=dh)
                    if model=='reserve':
                        row['vs_cap']=eq.iloc[-1]-cap.iloc[-1]
                        diff=risk.returns(eq)-risk.returns(cap)
                        row['cap_low'],row['cap_high']=risk.block(diff)
                        row['cap_mean']=diff.mean()
                    if model not in controls:
                        values=check.audit(zip(frame.index.strftime('%Y-%m-%d'),c,sat,ref.full,peaks))
                        for field,value in values.items():
                            check.compare(field,value,row[field])
                        if model!='reserve':
                            old=prior.loc[tuple(key.values())+(model,)]
                            for field in old.index.intersection(row.keys()):
                                if field not in ('peak_asset','peak_date'):
                                    check.compare(field,old[field],row[field])
                    results.append(row)
                    if era=='late':
                        for year in (2020,2022):
                            move,dd=risk.stress(eq,year)
                            crises.append(dict(**key,model=model,year=year,change_pct=move,dd_pct=dd))
    summary=[]
    for name,g in pd.DataFrame(results).groupby('model',sort=False):
        summary.append(dict(model=name,n=len(g),min_cagr=g.cagr_pct.min(),max_dd=g.dd_pct.max(),
            min_ex5=g.ex5.min(),peak=g.peak_pct.max(),max_days=g.over_days.max(),
            rho_min=g.rho.min(),rho_max=g.rho.max(),wins_base=(g.vs_base>0).sum(),
            cagr_ok=(g.cagr_pct>=12).sum(),dd_ok=(g.dd_pct<15).sum(),interval_ok=(g.low_pp>0).sum(),
            block_ok=(g.block_low>0).sum(),passed=g.passed.sum()))
    for name,rows in [('cases',results),('summary',summary),('crises',crises),('orders22',pd.concat(logs))]:
        trend51.write(rows,out,name)


if __name__=='__main__':
    run(*map(Path,sys.argv[1:]))
