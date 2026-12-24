"""Offline portfolio and timing tests #2486."""
import sys,heapq
from pathlib import Path
import pandas as pd
import numpy as np
from reentry import start_hour,short_leg
from match40 import audit
sys.path.insert(0,'../m1530')
from run30 import inputs,custom,START,END,interval,save,_weekly

def prepare(rows):
    c=pd.read_csv('../m1510/calendar.csv').set_index('coin')
    a=pd.read_csv('../m1535/attribution.csv').set_index('coin')
    for r in rows:
        k=r['coin']
        gap=int(c.loc[k].ok_age)-30
        bucket='same' if gap==0 else 'okx_first' if gap>0 else 'binance_first'
        assert a.loc[k].bucket==bucket
        r.update(gap=abs(gap),bucket=bucket)
    a['gap']=(c.loc[a.index].ok_age-30).abs()
    a['band']=pd.cut(a.gap,[-1,0,7,30,np.inf],labels=['0','1-7','8-30','31+'])
    cuts=[]
    for drop in (False,True):
        b=a[a.year!=2025] if drop else a
        for keys in [['band'],['band','bucket']]:
            z=b.groupby(keys,observed=True).agg(n=('net','size'),net=('net','sum'),stop_rate=('stop','mean'),delta=('delta','sum')).reset_index()
            if len(keys)==1:z['bucket']='all'
            cuts.append(z.assign(ex2025=drop))
    save(pd.concat(cuts),'gaps')

def simulate(rows,rule,bp=7,slip=0,omit=0):
    curve=np.zeros((END-START).days*24+1)
    occupied=[]
    trades=[]
    blocked=0
    queue=[((pd.Timestamp(r['day'])-START).days*24,0,-r['volume'],r['coin'],r) for r in rows if int(r['day'][:4])!=omit]
    heapq.heapify(queue)
    while queue:
        h,offset,vol,c,r=heapq.heappop(queue)
        occupied=[t for t in occupied if t>h]
        if len(occupied)>=4 or 5000+curve[:h+1].sum()<(len(occupied)+1)*250+250*bp/10000:
            blocked+=1
            continue
        if offset:
            pnl,m,why=short_leg(r['book'],offset,bp,slip)
        else:
            active=rule=='always' or (rule=='binance' and r['bucket']=='binance_first') or (
                rule in ('conditional','reentry') and r['bucket']!='same')
            sig=r['warnings']['alert']
            at=sig[0]+1 if active and sig else 120
            pnl,m,why=custom(r['book'],at,bp,slip)
            if rule=='reentry' and why=='warning':
                nxt=start_hour(r['book'][1],at)
                if nxt is not None:heapq.heappush(queue,(h+nxt,nxt,vol,c,r))
        occupied.append(h+len(pnl)-1)
        curve[h:h+len(pnl)]+=np.diff(pnl,prepend=0.)
        trades.append(dict(rule=rule,coin=c,day=r['day'],offset=offset,reason=why,slots=len(occupied),**m))
    z=pd.DataFrame(trades)
    eq=np.r_[5000.,5000+curve.cumsum()]
    w=_weekly(z)
    np.testing.assert_allclose(w.sum(),eq[-1]-5000,atol=1e-7)
    return z,dict(rule=rule,bp=bp,slip=slip,omit=omit,n=len(z),blocked=blocked,net=w.sum(),
        dd=100*(1-eq/np.maximum.accumulate(eq)).max(),ex5=w.sum()-sum(sorted(w[w>0])[-5:]))

def run(rows):
    prepare(rows)
    ledgers={}
    runs=[]
    annual=[]
    for rule in ['hold','always','conditional','binance','reentry']:
        for omit in [0,2025,2023,2024,2026]:
            for bp,slip in ([(7,0),(14,0),(14,50)] if omit in (0,2025) else [(7,0)]):
                z,m=simulate(rows,rule,bp,slip,omit)
                runs.append(m)
                if not omit and bp==7:ledgers[rule]=z
        for year,g in ledgers[rule].groupby(ledgers[rule].day.str[:4]):
            annual.append(dict(rule=rule,year=year,n=len(g),net=g.net.sum()))
    save(pd.DataFrame(annual),'annual')
    save(pd.concat(ledgers.values()),'trades')
    t=pd.DataFrame(runs)
    save(t,'runs')
    out=t.query('bp==7 and omit==0').set_index('rule')[['n','blocked','net','dd','ex5']].copy()
    for col,test,metric in [('double','bp==14 and slip==0 and omit==0','net'),
        ('ex2025','omit==2025 and bp==7','net'),('stress','omit==2025 and slip==50','ex5')]:
        out[col]=t.query(test).set_index('rule')[metric]
    comparisons=[]
    for k,z in ledgers.items():
        for base in (['hold','always'] if k=='conditional' else ['hold']):
            comparisons.append(dict(rule=k,base=base,**interval(ledgers[base],z,False)))
    save(pd.DataFrame(comparisons),'comparisons')
    save(out.reset_index(),'summary')
    print(out.round(3).to_string())

if __name__=='__main__':
    root,book,metrics,prior,controls=map(Path,sys.argv[1:])
    audit(prior,controls)
    run(inputs(root,book,metrics))
