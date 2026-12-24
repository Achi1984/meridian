"""Offline preregistered M13.46–50. No orders or exchange access."""
import sys
from pathlib import Path
from datetime import date,timedelta
import numpy as np
import pandas as pd
from account50 import simulate
from independent50.reference import trigger,depth_size

HERE=Path(__file__).resolve().parent
ROOT=HERE.parent
sys.path.insert(0,str(ROOT/'half'))
from replay import young,seven,weekly,test_matrix,holm

MODES=('base','half','depth','funding','combined')
SCENARIOS=('normal','double','delay','gap','extreme')


def cap(raw,depth):
    if not all(isinstance(v,(int,float)) and not isinstance(v,bool) and np.isfinite(v) for v in (raw,depth)):
        return 0.
    value=min(raw,.01*depth)
    return value if value>=5 else 0.


def checked_cap(raw,depth):
    result=cap(raw,depth)
    if result!=depth_size(raw,depth):
        raise ValueError('depth reference mismatch')
    return result


def decide(carry,squeeze,end):
    hits=np.flatnonzero(carry[:end]<=-.005)
    when=int(hits[0])+1 if len(hits) else end
    if squeeze is not None and 0<squeeze<min(when,end):
        return squeeze,'squeeze'
    if when<end:
        return when,'funding'
    return None,None


def stress(stop,price,scenario):
    if scenario not in SCENARIOS:
        raise ValueError(scenario)
    t,x,why=stop
    if why=='stop':
        if scenario in ('delay','extreme'):
            t=min(t+5,len(price)-1)
            x=max(x,price[t])
        x*=dict(gap=1.05,extreme=1.20).get(scenario,1.)
    return t,x,why


def setup(data,mode,scenario):
    if mode not in MODES:
        raise ValueError(mode)
    group=seven(data,'base')
    for s,r in zip(group,data):
        s.depth=r.depth
        s.cause=None
        end=s.stop[0]
        if mode in ('funding','combined'):
            s.part,s.cause=decide(r.carry,r.alarm if mode=='combined' else None,end)
        elif mode=='half' and r.alarm and r.alarm<end:
            s.part,s.cause=r.alarm,'squeeze'
        s.stop=stress(s.stop,s.price,scenario)
    return group


def inputs():
    data=young()
    events=pd.read_csv(ROOT/'events2329.csv').query("age==7 and phase=='flat'")
    depths=events.set_index(['coin','day'],verify_integrity=True).depth
    for r in data:
        if r.day+timedelta(days=5)>=date(2026,12,1):
            raise ValueError('cutoff')
        r.depth=depths[r.coin,str(r.day)]
        end=seven([r],'base')[0].stop[0]
        for sq in (None,r.alarm):
            if decide(r.carry,sq,end)!=trigger(r.carry.tolist(),sq,end):
                raise ValueError('alarm reference mismatch')
    return data


def run():
    data=inputs()
    rows=[]
    vectors=[]
    fills=[]
    control=pd.read_csv(ROOT/'half/results.csv')
    for mode in MODES:
        limit=checked_cap if mode in ('depth','combined') else lambda raw,depth:raw
        for scenario in SCENARIOS:
            bp=10 if scenario=='normal' else 20
            stats,ledger=simulate(setup(data,mode,scenario),bp,limit)
            info=dict(mode=mode,scenario=scenario,bp=bp)
            fills.extend(dict(**info,**r) for r in ledger)
            f=pd.DataFrame(ledger)
            if mode in MODES[:2] and scenario in SCENARIOS[:2]:
                old=control[(control['mode']==mode)&(control.bp==bp)].iloc[0]
                for k in ('n','net','dd_pct','worst','ex5','over_plan','fees','funding'):
                    np.testing.assert_allclose(stats[k] if k in stats else f[k].sum(),old[k],atol=1e-7,rtol=0)
            if mode in MODES[2:] and scenario=='normal':
                vectors.append(weekly(f.day,f.net))
            cut=date(2024,1,1)
            rows.append(dict(**info,**stats,early=f.net[f.day<cut-timedelta(days=5)].sum(),
                     late=f.net[f.day>=cut].sum(),fees=f.fees.sum(),funding=f.funding.sum(),
                     capped=(f.amount<f.before).sum(),squeeze_count=(f.cause=='squeeze').sum(),
                     funding_count=(f.cause=='funding').sum(),excess=(-f.net-f.planned).clip(lower=0).sum()))
    t,p=test_matrix(np.column_stack(vectors))
    history=pd.read_csv(ROOT/'half/family.csv')[['id','p']]
    if len(history)!=95:
        raise ValueError('prior family')
    fam=pd.concat([history,pd.DataFrame(dict(id=['D7-'+m for m in MODES[2:]],p=p))],ignore_index=True)
    fam['holm98']=holm(fam.p.to_numpy())
    for i,mode in enumerate(MODES[2:]):
        normal,double=[r for r in rows if r['mode']==mode][:2]
        adj=fam.holm98.iloc[95+i]
        normal.update(t=t[i],p=p[i],holm98=adj,bonf=min(1.,98*p[i]),
            passes=bool(t[i]>3 and adj<=.05 and 98*p[i]<=.05 and double['ex5']>0 and
                 all(r['n']>=100 and min(r['early'],r['late'])>0 and r['dd_pct']<15 and
                     not r['liquidations'] and not r['halted'] for r in (normal,double))))
    for name,df in [('family',fam),('results',pd.DataFrame(rows)),('fills',pd.DataFrame(fills))]:
        df.to_csv(HERE/(name+'.csv'),index=False,float_format='%.11f')


if __name__=='__main__':
    run()
