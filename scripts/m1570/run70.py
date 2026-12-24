"""Offline replay #2504. Run from scripts/m1570."""
import json,sys
from pathlib import Path
import numpy as np
import pandas as pd
sys.path.insert(0,'../m1565')
from run65 import base,account,custom,leg,interval,save,concentration,PRIOR

def timing(prices,oi,volumes):
    from check1570.reference import signal
    ready=0
    at=120
    for h in range(6,119):
        a,b,c=map(float,prices[h-6:h+1:3])
        u,v=oi[h-3],oi[h]
        window=volumes[h-6:h]
        valid=all(t is not None and np.isfinite(t) and t>0 for t in (a,b,c,u,v,*window))
        ready+=int(valid)
        yes=valid and c/b>=1.05 and c/b>b/a and v<u and sum(window[3:])>sum(window[:3])
        if yes!=signal(a,b,c,u,v,window):raise ValueError(('reference',h))
        if yes:at=min(at,h+1)
    return at,ready

def archives(folder):
    result={}
    for i in range(8):
        for c,d,data,*_ in map(json.loads,(folder/f'bundle{i}.jsonl').read_text().splitlines()):
            if d>='2026-11-26' or (c,d) in result:raise ValueError('archive')
            result[c,d]=data
    assert set(result)==set(pd.read_csv('jobs.csv')[['coin','day']].itertuples(index=False,name=None))
    return result

def setup(rows,old,new):
    raw=archives(old)
    volumes=archives(new)
    panel=pd.read_csv(PRIOR/'eligibility.csv').set_index(['coin','day','age'],verify_integrity=True)
    records=[]
    pools={k:[] for k in ('guard30','dynamic','mix','staged','long','switch')}
    for row in rows:
        r,b,f,cl,h=row
        x=panel.loc[r.coin,r.day,r.age]
        if not x.keep:continue
        at=120 if pd.isna(x.fill_hour) else int(x.fill_hour)
        long=r.age==30 and r.breakout==1
        for k in ('mix','staged','switch'):
            pools[k].append((row,at,k=='switch' and long))
        if r.age!=30:continue
        if long:pools['long'].append((row,120,True))
        dynamic=120
        if x.status=='different':
            key=r.coin,r.day
            events={k:v for part in raw[key] if part for k,v in part.items()}
            oi=[events.get(str(pd.Timestamp(r.day)+pd.Timedelta(hours=j,minutes=-15))) for j in range(120)]
            assert len(volumes[key])==120
            dynamic,ready=timing(b[:,0],oi,volumes[key])
            records.append(dict(coin=r.coin,day=r.day,ready=ready,old_hour=at,new_hour=dynamic))
        pools['guard30'].append((row,at,False))
        pools['dynamic'].append((row,dynamic,False))
    save(pd.DataFrame(records),'coverage')
    return pools

def staged(row,at,bp,slip):
    curve,m,reason=custom(row,at,bp,slip)
    curves=[curve]
    stats=[m]
    fills=[]
    for level in (.9,.8):
        hits=np.flatnonzero(row[1][:119,0]<=row[0].entry*level)
        t=int(hits[0])+1 if len(hits) else 120
        part,report,why=custom(row,min(t,at),bp,slip)
        if why=='warning' and t<at:fills.append(t)
        curves.append(np.pad(part,(0,len(curve)-len(part)),mode='edge'))
        stats.append(report)
    result={k:sum(s[k] for s in stats)/3 for k in ('net','price','credit','fees')}
    result.update(hour=m['hour'],parts=len(fills))
    return np.mean(curves,axis=0),result,reason

def evaluate(pools):
    runs=[]
    summary=[]
    books={}
    for rule,items in pools.items():
        for bp,slip in [(7,0),(14,0),(14,50)]:
            trades=[]
            for row,at,long in items:
                if long:
                    pnl,m=leg(row,1,bp,slip)
                    reason='stop' if m['hour']<120 else 'expiry'
                else:
                    pnl,m,reason=(staged if rule=='staged' else custom)(row,at,bp,slip)
                trades.append((row[0],row[-1],pnl,dict(**m,reason=reason,side=1 if long else -1)))
            for omit in (False,True):
                z,_,stats=account(trades,omit,bp,120)
                stats.update(stops=(z.reason=='stop').sum(),warnings=(z.reason=='warning').sum())
                runs.append(dict(rule=rule,bp=bp,slip=slip,omit=omit,**stats))
                if bp==7 and not omit:
                    books[rule]=z
                    save(z,'ledger_'+rule)
        z=books[rule]
        if rule in ('guard30','mix'):
            ref=pd.read_csv('../m1565/main_'+rule+'.csv')
            pd.testing.assert_frame_equal(z,ref,check_exact=False,atol=1e-7)
        ctrl={'dynamic':'guard30','staged':'mix','switch':'mix'}.get(rule)
        normal,no25,double,_,_,stress=runs[-6:]
        comparison=interval(books[ctrl],z,False) if ctrl else {}
        summary.append(dict(rule=rule,control=ctrl,n=len(z),warnings=normal['warnings'],
            net=normal['net'],dd=normal['dd'],double=double['net'],ex2025=no25['net'],
            year2026=z.net[z.day.str.startswith('2026')].sum(),stress=stress['ex5'],
            **concentration(z.net.tolist()),**comparison))
    save(pd.DataFrame(runs),'runs')
    save(pd.DataFrame(summary),'summary')

if __name__=='__main__':
    from attrib70 import analyze
    analyze()
    root,late,hour,early,old,new=map(Path,sys.argv[1:])
    rows,_=base(root,late,hour,early)
    evaluate(setup(rows,old,new))
