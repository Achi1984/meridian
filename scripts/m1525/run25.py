"""Offline replay of #2477. Run from scripts/m1525."""
import sys
from pathlib import Path
import numpy as np
import pandas as pd
from exits25 import planned
from check1525.reference import liquid
sys.path.insert(0,'../m1520')
from run20 import START,END,load,leg,save
from bootstrap import _weekly

def classify(rows):
    for r in rows:
        prior=[(x['volume'],x['depth']) for x in rows if x['day']<r['day']
               and all(np.isfinite(x[k]) and x[k]>0 for k in ('volume','depth'))]
        v,d=np.median(prior,axis=0) if len(prior)>=5 else (np.nan,np.nan)
        r.update(history=len(prior),v_min=v,d_min=d,down=r['move']<0,
                 rising=np.isfinite(r['oi']) and r['oi']>0,
                 high_v=np.isfinite(r['volume']) and r['volume']>=v,
                 deep=np.isfinite(r['depth']) and r['depth']>=d)
        r['liquid']=r['high_v'] and r['deep']

def replay(row,kind,bp,slip):
    order,a,f,*_=row
    curve,m=leg(row,-1,bp,slip)
    k=planned(a[:,0],order.entry,kind)
    t=m['hour']
    if t<k or k==120:
        return curve,m,'stop' if t<120 else 'expiry'
    x=a[k,0]/order.entry
    fee=bp/10000
    if t==k and (x>=1.10 or 1-x+f[k]-fee*(1+x)<=-.10):
        return curve,m,'stop'
    m=dict(hour=k,price=250*(1-x),credit=250*f[k],fees=250*fee*(1+x))
    m['net']=m['price']+m['credit']-m['fees']
    return np.r_[curve[:k],m['net']],m,kind

def account(rows,rule,bp,slip,omit):
    book=np.zeros((END-START).days*24+1)
    occupied=[]
    trades=[]
    for r in rows:
        if not r['down'] or (omit and r['day'].startswith('2025')):continue
        joint=r['liquid'] and r['rising']
        passed=dict(oi=r['rising'],quality=r['liquid'],volume=r['high_v'],depth=r['deep'],
                    warm=r['history']>=5,joint=joint,full=joint)
        if not passed.get(rule,True):continue
        h=(pd.Timestamp(r['day'])-START).days*24
        occupied=[t for t in occupied if t>h]
        if len(occupied)>=4 or 5000+book[:h+1].sum()<(len(occupied)+1)*250+250*bp/10000:continue
        kind=rule if rule in ('squeeze','trail','target') else ('combo' if rule=='full' else 'hold')
        pnl,m,why=replay(r['book'],kind,bp,slip)
        occupied.append(h+len(pnl)-1)
        book[h:h+len(pnl)]+=np.diff(pnl,prepend=0.)
        trades.append(dict(rule=rule,coin=r['coin'],day=r['day'],reason=why,**m))
    z=pd.DataFrame(trades,columns='rule coin day reason hour price credit fees net'.split())
    eq=np.r_[5000.,5000+book.cumsum()]
    w=_weekly(z)
    np.testing.assert_allclose(w.sum(),eq[-1]-5000,atol=1e-7)
    return z,dict(rule=rule,bp=bp,slip=slip,omit=omit,n=len(z),net=w.sum(),
        dd=100*(1-eq/np.maximum.accumulate(eq)).max(),ex5=w.sum()-sum(sorted(w[w>0])[-5:]))

def interval(a,b,primary):
    d=_weekly(b)-_weekly(a)
    n=len(d)
    starts=np.random.default_rng(1520).integers(n,size=(5000,(n+3)//4,1))
    idx=((starts+np.arange(4))%n).reshape(5000,-1)[:,:n]
    q=1.25 if primary else 2.5
    lo,hi=np.percentile(d[idx].mean(axis=1),[q,100-q])
    return dict(delta_week=d.mean(),level=100-2*q,low=lo,high=hi)

def run(rows):
    classify(rows)
    history=[(r["day"],float(r["volume"]),float(r["depth"])) for r in rows]
    for r in rows:
        if liquid(history,r["day"],float(r["volume"]),float(r["depth"]))!=r["liquid"]:
            raise ValueError(r["coin"])
    save(pd.DataFrame([{k:v for k,v in r.items() if k not in ('book','opened','bench')} for r in rows]),'signals')
    ledgers={}
    runs=[]
    for rule in 'down oi quality warm volume depth squeeze trail target joint full'.split():
        for omit in [False,True]:
            for bp,slip in [(7,0),(14,0),(14,50)]:
                z,res=account(rows,rule,bp,slip,omit)
                runs.append(res)
                if bp==7 and not omit:ledgers[rule]=z
    tab=pd.DataFrame(runs)
    old=pd.read_csv('../m1520/results.csv').query("mode=='book' and rule=='down'")
    np.testing.assert_allclose(tab.iloc[:6][['net','dd','ex5']],old[['net','dd','ex5']],atol=1e-7)
    save(tab,'runs')
    save(pd.concat(ledgers.values()),'trades')
    out=tab.query('bp==7 and not omit').set_index('rule')[['n','net','dd','ex5']].copy()
    for col,test,metric in [('double','bp==14 and slip==0 and not omit','net'),
        ('ex2025','omit and bp==7','net'),('stress','omit and slip==50','ex5')]:
        out[col]=tab.query(test).set_index('rule')[metric]
    for k,z in ledgers.items():
        for name,value in interval(ledgers['down'],z,k in ('oi','quality')).items():
            out.loc[k,name]=value
    save(out.reset_index(),'summary')
    print(out.round(3).to_string())
if __name__=='__main__':run(load(*map(Path,sys.argv[1:])))
