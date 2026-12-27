"""Frozen decisions and independent execution dates, protocol #2980."""
from pathlib import Path
import sys
import numpy as np
import pandas as pd
import markets,trend51,portfolio71
from copilot31 import fees

NAMES=list(markets.ASSETS)


def plans(panel,era):
    p=panel.to_numpy()
    idx=panel.index.get_indexer(panel.loc[slice(*markets.ERAS[era])].index)
    choices={}
    for lag in (2,3):
        choices[lag]={i-idx[0]:portfolio71.weights(trend51.decision(p,i,lag),'budget')
                      for i,_ in trend51.months(panel,era)}
    return choices


def label(w):
    return NAMES[w.argmax()] if w.sum()>0 else 'cash'


def leg(frame,plan,mult,offset,initial):
    if offset not in (0,1,2) or initial<=0:
        raise ValueError('schedule')
    px=frame.to_numpy()
    shares=np.zeros(4)
    cash=initial
    holdings=np.empty_like(px)
    nav=np.empty(len(px))
    log=[]
    total=0.
    for i,price in enumerate(px):
        before=shares*price
        end=i==len(px)-1
        if i-offset in plan or end:
            target=np.zeros(4) if end else plan[i-offset]
            wealth=cash+before.sum()
            after,cash,cost=portfolio71.settle(before,cash,target,mult)
            if abs(after.sum()+cash+fees(before.tolist(),after.tolist(),mult)-wealth)>1e-8:
                raise ValueError('budget')
            total+=cost
            log.append(dict(date=frame.index[i].date(),wealth=wealth,cost=cost,market=label(target)))
            shares=after/price
        holdings[i]=shares*price
        nav[i]=holdings[i].sum()+cash
    if len(log)!=len(plan)+1 or np.any(nav<=0):
        raise ValueError('incomplete')
    for j,r in enumerate(log[:-1]):
        r['net_pct']=100*((log[j+1]['wealth'] if j<len(log)-2 else nav[-1])/r['wealth']-1)
    return nav,holdings,total,log[:-1]


def effects(v):
    x=np.asarray(v).reshape(2,2,2)
    return [float(np.mean(abs(np.diff(x,axis=k)))) for k in range(3)]


def replay(panel,era,mult,folder):
    frame=panel.loc[slice(*markets.ERAS[era])]
    choices=plans(panel,era)
    all_cases={}
    decisions=[]
    for lag,plan in choices.items():
        singles=[leg(frame,plan,mult,k,400) for k in range(3)]
        small=[leg(frame,plan,mult,k,400/3) for k in range(3)]
        for model,x in [('day1',singles[0]),('day2',singles[1]),('day3',singles[2])]:
            all_cases[lag,model]=x[:3]
        all_cases[lag,'staged']=tuple(sum(x[j] for x in small) for j in range(3))
        all_cases[lag,'fee_control']=tuple(sum(x[j] for x in singles)/3 for j in range(3))
        old=None
        for i,event in zip(plan,singles[0][-1],strict=True):
            current=event['market']
            stable=current==label(choices[5-lag][i])
            changed=old is not None and current!=old and current!='cash'
            decisions.append(dict(era=era,mult=mult,lag=lag,stable=stable,switch=changed,
                                  false_switch=changed and event['net_pct']<=0,**event))
            old=current
        for model in ('day1','day2','staged','fee_control'):
            nav,assets,cost=all_cases[lag,model]
            if np.any(assets.sum(axis=1)>nav+1e-7):
                raise ValueError('leverage')
            np.savez(folder/f'{era}_{mult}_{lag}_{model}.npz',nav=nav,assets=assets,cost=cost)
    return all_cases,decisions


def run(panel,out):
    base=pd.read_csv(out/'core.csv',parse_dates=['date'])
    prior=pd.read_csv(Path(portfolio71.__file__).with_name('ledger.csv'))
    rows,decisions,fees_log=[],[],[]
    for era in markets.ERAS:
        frame=panel.loc[slice(*markets.ERAS[era])]
        for mult in (1,2):
            cases,detail=replay(panel,era,mult,out)
            decisions.extend(detail)
            ends=[]
            for lag in (2,3):
                c=base.query('era==@era and mult==@mult and lag==@lag').set_index('date').loc[frame.index]
                old=prior.query('era==@era and mult==@mult and lag==@lag')
                ref=c.small+cases[lag,'day1'][0]
                if not np.allclose(ref.groupby(ref.index.to_period('M')).last(),old.mix,atol=1e-6,rtol=0):
                    raise ValueError('prior ledger')
                ends.append(c.small.iloc[-1])
                a,b,s,f=[cases[lag,k] for k in ('day1','day2','staged','fee_control')]
                fees_log.append(dict(era=era,mult=mult,lag=lag,day1=a[0][-1],day2=b[0][-1],
                                     staged=s[0][-1],fee_control=f[0][-1],timing=f[0][-1]-a[0][-1],
                                     fees_effect=s[0][-1]-f[0][-1],delta=s[0][-1]-a[0][-1],
                                     day1_cost=a[2],staged_cost=s[2],control_cost=f[2]))
            values=[c+cases[lag,k][0][-1] for c in ends for lag in (2,3) for k in ('day1','day2')]
            core,signal,execution=effects(values)
            rows.append(dict(era=era,mult=mult,core_abs=core,signal_abs=signal,execution_abs=execution,
                             coupled_delta=values[6]-values[0],core_delta=ends[1]-ends[0],
                             signal_delta=values[2]-values[0]))
    d=pd.DataFrame(decisions)
    stats=[]
    for keys,g in d.groupby(['era','mult','lag','stable']):
        selected=g[g.switch]
        stats.append(dict(zip(['era','mult','lag','stable'],keys),months=len(g),switches=len(selected),
                          false_switches=int(selected.false_switch.sum()),mean_switch_pct=selected.net_pct.mean(),
                          mean_pct=g.net_pct.mean()))
    for name,r in [('effects',rows),('staging',fees_log),('stability',stats),('decisions',decisions)]:
        trend51.write(r,out,name)


if __name__=='__main__':
    run(markets.data(Path(sys.argv[1])),Path(sys.argv[2]))
