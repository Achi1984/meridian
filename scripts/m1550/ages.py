"""Frozen offline age replay #2492. Run from scripts/m1550."""
import sys,csv
from pathlib import Path
from decimal import Decimal
import pandas as pd
import numpy as np
from check1550.reference import band
sys.path[:0]=['../m1490','../m1520']
from run90 import read
from run20 import leg,START,END,save
from bootstrap import _weekly

AGES=(7,14,30,60,90)

def classify(a,b):
    v=Decimal(b)/Decimal(a)
    k=sum(v>=x for x in (Decimal('.5'),Decimal(1),Decimal('1.5')))
    if band(float(a),float(b))!=k:raise ValueError((a,b,k))
    return k

def inputs(root,late,hour,early):
    prices={}
    for i in range(8):
        with (root/f'days{i}.csv').open() as f:
            for c,d,o,*_ in csv.reader(f):
                if d=='missing':continue
                if d>='2026-12-01':raise ValueError(d)
                prices[c,d]=o
    rates=read(root,'extra')|read(late,'late')
    paths=read(hour,'hour')|read(early,'hour')
    x=pd.concat([pd.read_csv(p,float_precision='round_trip') for p in Path('../m1485').glob('panel????.csv')])
    x=x[x.age.isin(AGES)].sort_values(['day','volume','coin'],ascending=[True,False,True])
    rows={a:[] for a in AGES}
    gaps=[]
    for r in x.itertuples():
        k=r.coin,r.day
        day=pd.Timestamp(r.day)
        assert START<=day and day+pd.Timedelta(days=5)<END
        if r.status!='ok' or len(paths[k])!=120 or not all(paths[k]):
            gaps.append((*k,r.age,r.status if r.status!='ok' else 'hour_gap'))
            continue
        b=np.array(paths[k])
        assert b.shape==(120,4) and np.isfinite(b).all() and b.min()>0 and b[0,0]==r.entry
        assert (b[:,1]==b.max(axis=1)).all() and (b[:,2]==b.min(axis=1)).all()
        f=np.zeros(121)
        for h,_,rate,mark in rates[k]:
            if 0<h<=120:f[h]+=rate*mark/r.entry
        assert np.isclose(f.sum()*100,r.paid,atol=1e-8,rtol=0)
        price=lambda j:prices[r.coin,str((day-pd.Timedelta(days=j)).date())]
        cl=classify(price(r.age-1),price(1))
        rows[r.age].append((r,b,f.cumsum(),cl,(day-START).days*24))
    save(pd.DataFrame(gaps,columns=['coin','day','age','reason']),'age_gaps')
    return rows

def account(items,omit,bp):
    changes=np.zeros((END-START).days*24+1)
    active=[]
    trades=[]
    skipped=cash=0
    for r,h,pnl,m in items:
        if omit and r.day.startswith('2025'):continue
        active=[t for t in active if t>h]
        if len(active)>=4:
            skipped+=1
            continue
        if 5000+changes[:h+1].sum()<(len(active)+1)*250+250*bp/10000:
            cash+=1
            continue
        active.append(h+len(pnl)-1)
        changes[h:h+len(pnl)]+=np.diff(pnl,prepend=0.)
        trades.append((r.coin,r.day,m['hour'],m['net']))
    z=pd.DataFrame(trades,columns=['coin','day','hour','net'])
    eq=np.r_[5000.,5000+changes.cumsum()]
    w=_weekly(z)
    np.testing.assert_allclose(w.sum(),eq[-1]-5000,atol=1e-6)
    return z,dict(n=len(z),skipped=skipped,cash=cash,stops=(z.hour<120).sum(),net=w.sum(),
        dd=100*(1-eq/np.maximum.accumulate(eq)).max(),ex5=w.sum()-sum(sorted(w[w>0])[-5:]))

def compare(a,b):
    d=_weekly(a)-_weekly(b)
    n=len(d)
    starts=np.random.default_rng(1520).integers(n,size=(5000,(n+3)//4,1))
    idx=((starts+np.arange(4))%n).reshape(5000,-1)[:,:n]
    low,high=np.percentile(d[idx].mean(axis=1),[.3125,99.6875])
    return dict(delta_week=d.mean(),low=low,high=high)

def run(rows):
    common=set.intersection(*({r.coin for r,*_ in rows[a]} for a in AGES))
    stats=[]
    events=[]
    ledgers={}
    for side in (-1,1):
        for age in AGES:
            for bp,slip in [(7,0),(14,0),(14,50)]:
                items=[]
                for row in rows[age]:
                    r,b,f,cl,h=row
                    pnl,m=leg(row,side,bp,slip)
                    items.append((r,h,pnl,m))
                    if bp==7:events.append(dict(coin=r.coin,age=age,side=side,band=cl,net=m['net'],common=r.coin in common))
                for scope in ('matched','all'):
                    selected=items if scope=='all' else [u for u in items if u[0].coin in common]
                    for omit in (False,True):
                        z,res=account(selected,omit,bp)
                        stats.append(dict(scope=scope,side=side,age=age,bp=bp,slip=slip,omit=omit,eligible=len(selected),**res))
                        if not omit and bp==7:ledgers[scope,side,age]=z
    tab=pd.DataFrame(stats)
    save(tab,'age_runs')
    e=pd.DataFrame(events)
    for scope in ('matched','all'):
        subset=e[e.common] if scope=='matched' else e
        groups=subset.groupby(['side','age','band']).net.agg(n='size',mean='mean',median='median',wins=lambda x:(x>0).sum())
        save(groups.reset_index(),'bands_'+scope)
    keys=['scope','side','age']
    out=tab.query('bp==7 and not omit').set_index(keys)[['eligible','n','skipped','cash','net','dd','ex5']].copy().sort_index()
    for col,test,metric in [('double','bp==14 and slip==0 and not omit','net'),
        ('ex2025','omit and bp==7','net'),('stress','omit and slip==50','ex5')]:
        out[col]=tab.query(test).set_index(keys)[metric]
    years=[]
    for (s,k,a),z in ledgers.items():
        for year,g in z.groupby(z.day.str[:4]):
            years.append(dict(scope=s,side=k,age=a,year=year,n=len(g),net=g.net.sum(),best=g.net.max()))
        if s=='matched':
            for key,v in compare(z,ledgers[s,k,30]).items():out.loc[(s,k,a),key]=v
    save(pd.DataFrame(years),'age_years')
    save(out.reset_index(),'age_summary')
    for s in ('matched','all'):
        for k in (-1,1):
            wide=pd.concat([ledgers[s,k,a].set_index('coin').net.rename('D'+str(a)) for a in AGES],axis=1)
            save(wide.reset_index(),'ledger_'+s+('_short' if k==-1 else '_long'))
    print(out.round(2).to_string())

if __name__=='__main__':run(inputs(*map(Path,sys.argv[1:])))
