"""Offline replay of plan #2498. Run in scripts/m1560."""
import sys,json,csv
from pathlib import Path
import numpy as np
import pandas as pd
sys.path[:0]=['../m1555','../m1530']
from run55 import base,account,archive,decode,walk,reprice,save,interval
from run30 import custom
from ages import read
from check1560.reference import residual
from year60 import analyze

def alternative(values,age):
    cut={7:3,30:21}[age]
    if len(values)!=age-2 or not all(np.isfinite(v) and v>0 for v in values):return False
    return np.median(values[cut:])>=np.median(values[:cut])

def alert(bars,oi,rates):
    # Hour h is the open of bar h. Do not use any rate at or after h.
    at=120
    complete=0
    for h in range(4,120):
        prev,now=oi[h-3],oi[h]
        known=[rate for ms,rate in rates if ms<h*3600000]
        if not known or not np.isfinite([prev,now,known[-1]]).all() or min(prev,now)<=0:continue
        complete+=1
        if bars[h,0]*20>=bars[h-3,0]*21 and now<prev and known[-1]<=0:
            at=min(at,h+1)
    return at,complete

def prepare(rows,ids,root,late,old,folder):
    raw={}
    for i in range(8):
        for c,d,parts,x in map(json.loads,(folder/f'bundle{i}.jsonl').read_text().splitlines()):
            assert d<'2026-11-26' and (c,d) not in raw
            raw[c,d]=({k:v for p in parts if p for k,v in p.items()},x)
    assert set(raw)==set(pd.read_csv('jobs.csv')[['coin','day']].itertuples(index=False,name=None))
    volumes={}
    for i in range(8):
        with (root/f'days{i}.csv').open() as fp:
            for c,d,_,_,v in csv.reader(fp):
                if d=='missing':continue
                if d>='2026-12-01':raise ValueError(d)
                volumes[c,d]=float(v)
    cal=pd.read_csv('../m1510/calendar.csv').set_index('coin')
    rates=read(root,'extra')|read(late,'late')
    ok=archive(old)
    groups={'main':[],'binance':[],'okx':[]}
    details=[]
    for row in rows:
        r,b,f,cl,h=row
        c,d=r.coin,r.day
        values=[volumes.get((c,str((pd.Timestamp(d)-pd.Timedelta(days=i)).date())),np.nan) for i in range(r.age-1,1,-1)]
        keep=r.age==30 or c in ids
        alt=alternative(values,r.age)
        start=cal.loc[c].launch if c in cal.index else None
        if pd.isna(start) or start>=d:status='unknown_at_entry'
        elif start==cal.loc[c].bn_start:status='same'
        else:status='different'
        at=120
        ready=0
        why='not_eligible'
        other_at=120
        if keep and status=='different':
            events,x=raw[c,d]
            oi=[events.get(str(pd.Timestamp(d)+pd.Timedelta(hours=j,minutes=-15)),np.nan) for j in range(120)]
            bn_rates=[(t*3600000,v) for t,_,v,_ in rates[c,d]]
            at,ready=alert(b,oi,bn_rates)
            x=ok[c] if r.age==30 else x
            decoded,why=decode(r,x)
            if why=='ok':
                bid,why=walk(x)
                if why=='ok':
                    order,bars,fund,*_=reprice(decoded,bid,x)
                    ox=(r._replace(entry=order.entry,exit=order.exit),bars,fund,cl,h)
                    other_at,_=alert(bars,oi,[(t*60000+ms,v) for t,ms,v,_ in x['rates']])
                    groups['binance'].append((row,True,alt,at))
                    groups['okx'].append((ox,True,alt,other_at))
        groups['main'].append((row,keep,alt,at))
        details.append(dict(coin=c,day=d,age=r.age,keep=keep,alt=alt,status=status,oi_hours=ready,
            fill_hour=at if at<120 else None,okx=why,okx_fill=other_at if other_at<120 else None))
    save(pd.DataFrame(details),'eligibility')
    return groups

def evaluate(groups):
    ledgers={}
    runs=[]
    for scope,rows in groups.items():
        for rule in (['base','guard','alt7','alt_both'] if scope=='main' else ['base','guard']):
            for bp,slip in [(7,0),(14,0),(14,50)]:
                items=[]
                for row,keep,alt,at in rows:
                    r=row[0]
                    if not {'base':keep,'guard':keep,'alt7':r.age==30 or alt,'alt_both':alt}[rule]:continue
                    pnl,m,why=custom(row,at if rule=='guard' else 120,bp,slip)
                    items.append((r,row[-1],pnl,dict(**m,reason=why)))
                for omit in (False,True):
                    z,skips,stats=account(items,omit,bp,120)
                    runs.append(dict(scope=scope,rule=rule,bp=bp,slip=slip,omit=omit,alerts=(z.reason=='warning').sum(),**stats))
                    if not omit and bp==7:
                        ledgers[scope,rule]=z
                        if scope=='main':save(z,'ledger_'+rule)
    t=pd.DataFrame(runs)
    old=pd.read_csv('../m1555/runs.csv').query("scope=='main' and rule=='mix_filter'")
    cols=['n','net','dd','ex5']
    np.testing.assert_allclose(t.query("scope=='main' and rule=='base'")[cols],old[cols],atol=1e-7)
    save(t,'runs')
    out=t.query('bp==7 and not omit').set_index(['scope','rule'])[['n','alerts','net','dd','ex5']].copy().sort_index()
    for col,test,metric in [('double','bp==14 and slip==0 and not omit','net'),
        ('ex2025','omit and bp==7','net'),('stress','omit and slip==50','ex5')]:
        out[col]=t.query(test).set_index(['scope','rule'])[metric]
    for (s,k),z in ledgers.items():
        key=(s,k)
        for n in (5,10,20):
            rest=z.net.sum()-z.net[z.net>0].nlargest(n).sum()
            assert np.isclose(rest,residual(z.net.tolist(),n),atol=1e-7,rtol=0)
            out.loc[key,'ex'+str(n)+'trades']=rest
        for name,value in interval(ledgers[s,'base'],z,False).items():out.loc[key,name]=value
    save(out.reset_index(),'summary')
    ref=ledgers['main','base']
    analyze(ref.copy())
    delta=[]
    for scope in groups:
        a,b=[ledgers[scope,k].set_index(['coin','day','age']) for k in ('base','guard')]
        diff=a[['net']].join(b[['net','reason','hour']],how='outer',lsuffix='_old')
        diff['delta']=diff.net.fillna(0)-diff.net_old.fillna(0)
        delta.append(diff[diff.delta.abs()>1e-8].reset_index().assign(scope=scope))
    save(pd.concat(delta),'changes')
    print(out.round(3).to_string())

if __name__=='__main__':
    root,late,hour,early,old,folder=map(Path,sys.argv[1:])
    rows,ids=base(root,late,hour,early)
    evaluate(prepare(rows,ids,root,late,old,folder))
