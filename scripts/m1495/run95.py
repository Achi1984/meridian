"""Frozen offline USD-M comparison, #2459. Run in scripts/m1495."""
from pathlib import Path
import sys
import numpy as np
import pandas as pd
sys.path.insert(0,str(Path('../m1490').resolve()))
from run90 import inputs, metrics
from check1495.reference import threshold

RULES=('price','net','fixed','vol','D14','D30','D60','trail')
START=pd.Timestamp('2021-12-01')
END=pd.Timestamp('2026-12-01')

def size(rule,sigma):
    if not np.isfinite(sigma) or sigma<0:
        raise ValueError('sigma')
    if rule in ('price','net'):
        return 1000.
    if rule=='fixed':
        return 250.
    return 500. if sigma==0 else max(125.,min(500.,12.5/sigma))

def history(root):
    prices={}
    for i in range(8):
        x=pd.read_csv(root/f'days{i}.csv',header=None,names=['coin','day','open','close','volume'])
        x=x[x.day!='missing']
        if (x.day>='2026-12-01').any():
            raise ValueError('holdout')
        prices.update(zip(zip(x.coin,x.day),x.open.astype(float)))
    return prices

def prepare(root,late,hour):
    prices=history(root)
    rows=[]
    for r,b,f in inputs(root,late,hour):
        if r.age not in (14,30,60):
            continue
        d=pd.Timestamp(r.day)
        if d<START or d+pd.Timedelta(days=5)>=END:
            raise ValueError('range')
        opens=[prices[r.coin,str((d-pd.Timedelta(days=j)).date())] for j in range(8,0,-1)]
        sigma=np.sqrt(np.mean(np.diff(np.log(opens))**2))
        rows.append((r,b,f/1000,sigma,(d-START).days*24))
    if len(rows)!=1648:
        raise ValueError('unexpected sample')
    return rows

def route(r,b,credit,rule,bps,slip):
    fee=bps/10000
    limit=np.full(120,r.entry*110/100)
    if rule!='price':
        net=np.maximum(0,(1.10+credit[:120]-fee)*r.entry/(1+fee))
        limit=np.minimum(limit,net)
    if rule=='trail':
        low=np.minimum.accumulate(b[:-1,3])
        limit[1:]=np.minimum(limit[1:],np.where(low<=r.entry*.90,low*1.05,np.inf))
    hit=np.flatnonzero(b[:,1]>=limit)
    t=int(hit[0]) if len(hit) else 120
    fill=max(b[t,0],limit[t])*(1+slip/10000) if t<120 else r.exit
    prices=np.r_[b[:min(t+1,120),0],fill]/r.entry
    pnl=1-prices+credit[np.minimum(np.arange(len(prices)),t)]-fee
    pnl[-1]-=fee*prices[-1]
    return t,pnl

def check_limits(rows):
    checked=0
    for r,b,f,_,_ in rows:
        for bps in (7,14):
            for credit in np.unique(f[:120]):
                level=max(0,min(1.1,(1.1+credit-bps/10000)/(1+bps/10000)))*r.entry
                if not np.isclose(threshold(float(r.entry),float(credit),bps),level,rtol=1e-12,atol=1e-12):
                    raise ValueError((r.coin,r.day,credit))
                checked+=1
    print('reference checks',checked)

def account(rows,rule,bps,slip,omit):
    curve=np.zeros((END-START).days*24+1)
    cursor=0
    equity=5000.
    active={}
    trades=[]
    skipped=cash=0
    for r,b,f,sigma,h in rows:
        if (omit and r.day.startswith('2025')) or (rule.startswith('D') and rule!='D'+str(r.age)):
            continue
        active={c:v for c,v in active.items() if v[0]>h}
        if r.coin in active or len(active)>=4:
            skipped+=1
            continue
        equity+=curve[cursor:h+1].sum()
        cursor=h+1
        nominal=size(rule,sigma)
        cost=nominal*bps/10000
        if equity<sum(v[1] for v in active.values())+nominal+cost:
            cash+=1
            continue
        t,path=route(r,b,f,rule,bps,slip)
        pnl=nominal*path
        equity-=cost
        active[r.coin]=(h+len(path)-1,nominal)
        curve[h:h+len(path)]+=np.diff(pnl,prepend=0.)
        trades.append((r.coin,r.day,r.age,t,nominal,nominal*f[t],pnl[-1]))
    z=pd.DataFrame(trades,columns=['coin','day','age','hour','nominal','funding_credit','net'])
    eq=np.r_[5000.,5000+curve.cumsum()]
    np.testing.assert_allclose(eq[-1]-5000,z.net.sum(),atol=1e-7)
    dd=100*(1-eq/np.maximum.accumulate(eq)).max()
    stats=dict(rule=rule,bps=bps,slip=slip,omit=omit,**metrics(z),dd=dd,minimum=eq.min(),
               mean_size=z.nominal.mean(),breaches=(z.net<-.1*z.nominal-1e-8).sum(),
               capacity_skips=skipped,cash_skips=cash)
    return z,stats

def run(rows):
    check_limits(rows)
    stats=[]
    years=[]
    prior=pd.read_csv('../m1490/results.csv')
    for rule in RULES:
        for omit in (False,True):
            for bps,slip in [(7,0),(14,0),(14,50)]:
                z,m=account(rows,rule,bps,slip,omit)
                if rule=='price' and not slip:
                    base=prior[(prior.rule=='stop')&(prior.bps==bps)&(prior.omit==omit)].iloc[0]
                    for k in ('net','n','dd','ex5weeks','worst','stops'):
                        np.testing.assert_allclose(m[k],base[k],rtol=0,atol=1e-6)
                if not omit and bps==7:
                    z.to_csv(rule+'.csv',index=False,float_format='%.6f')
                    years.append(dict(rule=rule,**z.groupby(z.day.str[:4]).net.sum().to_dict()))
                stats.append(m)
    tab=pd.DataFrame(stats)
    tab.to_csv('results.csv',index=False,float_format='%.6f')
    pd.DataFrame(years).to_csv('years.csv',index=False,float_format='%.6f')
    def column(omit,bps,slip,key):
        return tab[(tab.omit==omit)&(tab.bps==bps)&(tab.slip==slip)].set_index('rule')[key]
    summary=tab[(~tab.omit)&(tab.bps==7)].set_index('rule')[['n','net','dd','worst','breaches','mean_size','ex5weeks']]
    summary['double']=column(False,14,0,'net')
    summary['ex2025']=column(True,7,0,'net')
    summary['stress']=column(True,14,0,'ex5weeks')
    summary['severe']=column(True,14,50,'ex5weeks')
    summary['target']=(summary.dd<20)&(summary.stress>0)&(summary.severe>0)
    print(summary.round(2).to_string())
    summary.to_csv('summary.csv',float_format='%.6f')

if __name__=='__main__':
    run(prepare(*map(Path,sys.argv[1:])))
