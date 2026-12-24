"""Offline portfolio comparisons, #2501. Run from scripts/m1565."""
from pathlib import Path
import math
import sys
import numpy as np
import pandas as pd

sys.path.insert(0,'../m1560')
from run60 import base, read, account, custom, archive, decode, walk, reprice, interval, save
from run20 import leg
from concentration65 import concentration

PRIOR=Path('../m1560')
CONTROLS={'mix':'mix','phase':'mix','d30':'d30','guard30':'d30','fund':'mix',
          'momentum':'d30','breakout':'d30'}

def trailing(events):
    window=[(h,i,v) for h,i,v,_ in events if -24<=h<0]
    if not window or window[0][0]!=-24 or window[-1][0]+window[-1][1]!=0:
        return np.nan
    # At a cadence switch, the preceding interval can still govern the gap.
    for (prev,old,_),(h,new,_) in zip(window,window[1:]):
        if h<=prev or h-prev not in (old,new):
            return np.nan
    values=[v for h,i,v in window]
    if not values or not np.isfinite(values).all():
        return np.nan
    return math.fsum(values)

def choose(age,keep,phase):
    if age==30:return True,True
    return bool(keep and phase=='flat'),False

def setup(rows,rates,old):
    from check1565.reference import select
    panel=pd.read_csv(PRIOR/'eligibility.csv').set_index(['coin','day','age'],verify_integrity=True)
    assert len(panel)==len(rows)
    ok=archive(old)
    pools={'main':{k:[] for k in CONTROLS},'okx':{'d30':[],'guard30':[]},
           'matched':{'d30':[],'guard30':[]}}
    decisions=[]
    for row in rows:
        r,b,f,cl,h=row
        key=r.coin,r.day,r.age
        if r.day>='2026-11-26':raise ValueError('scope')
        x=panel.loc[key]
        keep=bool(x.keep)
        phase,only=choose(r.age,keep,r.phase)
        assert (phase,only)==select(int(r.age),keep,r.phase)
        rate=trailing(rates[r.coin,r.day])
        pay=bool(keep and rate>=0)
        at=120 if pd.isna(x.fill_hour) else int(x.fill_hour)
        if at<120:assert x.status=='different' and keep and 5<=at<120
        decisions.append(dict(coin=r.coin,day=r.day,age=r.age,btc=r.phase,keep=keep,
                              phase=phase,rate=rate,fund=pay))
        for rule,enabled in [('mix',keep),('phase',phase),('guard30',only),('fund',pay)]:
            if enabled:pools['main'][rule].append((row,-1,at))
        if not only:continue
        pools['main']['d30'].append((row,-1,120))
        for k in ('momentum','breakout'):
            s=getattr(r,k)
            assert s in (-1,0,1)
            if s:pools['main'][k].append((row,int(s),120))
        if x.okx!='ok':continue
        data=ok[r.coin]
        decoded,why=decode(r,data)
        assert why=='ok'
        bid,why=walk(data)
        assert why=='ok'
        order,bars,fund,*_=reprice(decoded,bid,data)
        ox=r._replace(entry=order.entry,exit=order.exit),bars,fund,cl,h
        ox_at=120 if pd.isna(x.okx_fill) else int(x.okx_fill)
        for scope,item,exit_at in [('matched',row,at),('okx',ox,ox_at)]:
            pools[scope]['d30'].append((item,-1,120))
            pools[scope]['guard30'].append((item,-1,exit_at))
    save(pd.DataFrame(decisions),'decisions')
    return pools

def replay(items,bp,slip):
    result=[]
    for row,s,at in items:
        if s==1:
            pnl,m=leg(row,s,bp,slip)
            reason='stop' if m['hour']<120 else 'expiry'
        else:
            pnl,m,reason=custom(row,at,bp,slip)
        result.append((row[0],row[-1],pnl,dict(**m,reason=reason,side=s)))
    return result

def evaluate(pools):
    runs=[]
    summary=[]
    yearly=[]
    for scope,rules in pools.items():
        books={}
        for rule,items in rules.items():
            for bp,slip in [(7,0),(14,0),(14,50)]:
                trades=replay(items,bp,slip)
                for omit in (False,True):
                    z,_,stats=account(trades,omit,bp,120)
                    stats.update(stops=(z.reason=='stop').sum(),warnings=(z.reason=='warning').sum())
                    runs.append(dict(scope=scope,rule=rule,bp=bp,slip=slip,omit=omit,**stats))
                    if bp==7 and not omit:
                        books[rule]=z
                        save(z,scope+'_'+rule)
                        for year,g in z.groupby(z.day.str[:4]):
                            yearly.append(dict(scope=scope,rule=rule,year=year,n=len(g),net=g.net.sum(),
                                               warnings=(g.reason=='warning').sum()))
            z=books[rule]
            control=CONTROLS[rule]
            normal,exyear,double,_,_,stress=runs[-6:]
            summary.append(dict(scope=scope,rule=rule,control=control,n=len(z),warnings=normal['warnings'],
                net=normal['net'],dd=normal['dd'],double=double['net'],ex2025=exyear['net'],
                stress=stress['ex5'],**concentration(z.net.tolist()),
                **interval(books[control],z,rule in ('phase','guard30') and scope=='main')))
        if scope=='main':
            ref=pd.read_csv(PRIOR/'ledger_guard.csv')
            pd.testing.assert_frame_equal(books['mix'][ref.columns],ref,check_exact=False,atol=1e-7)
    for name,records in [('runs',runs),('summary',summary),('annual',yearly)]:
        save(pd.DataFrame(records),name)

if __name__=='__main__':
    root,late,hour,early,old=map(Path,sys.argv[1:])
    rows,ids=base(root,late,hour,early)
    evaluate(setup(rows,read(root,'extra')|read(late,'late'),old))
