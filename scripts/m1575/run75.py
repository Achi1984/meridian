"""Frozen offline comparisons #2507. Run from scripts/m1575."""
import sys
from pathlib import Path
import numpy as np
import pandas as pd
sys.path.insert(0,'../m1565')
from run65 import base,account,custom,leg,interval,save,concentration,PRIOR
from depth75 import classify

RULES=('switch','thirds','atr','only_long','only_short')

def trailing(bars,s):
    op,hi,lo,close=bars.T
    prev=np.r_[op[0],close[:-1]]
    tr=np.maximum(hi,prev)-np.minimum(lo,prev)
    best=np.maximum.accumulate(s*op)
    line=-np.inf
    for h in range(14,119):
        if best[h]<s*op[0]*(1+s*.1)-1e-12*op[0]:continue
        line=max(line,best[h]-2*tr[h-14:h].mean())
        if s*op[h]<=line:return h+1
    return 120

def prepare(rows):
    from check1575.reference import trail
    eligibility=pd.read_csv(PRIOR/'eligibility.csv').set_index(['coin','day','age'],verify_integrity=True)
    records=[]
    kept=[]
    for row in rows:
        r,b,*_=row
        if r.day>='2026-11-26':raise ValueError('scope')
        x=eligibility.loc[r.coin,r.day,r.age]
        if not x.keep:continue
        s=1 if r.age==30 and r.breakout==1 else -1
        at=120 if s==1 or pd.isna(x.fill_hour) else int(x.fill_hour)
        stop=trailing(b,s)
        assert stop==trail(b.tolist(),s),(r.coin,r.day,stop)
        records.append(dict(coin=r.coin,day=r.day,age=r.age,depth=r.depth,side=s,guard=at,atr=stop))
        kept.append(row)
    data=classify(pd.DataFrame(records))
    save(data,'signals')
    assert all((row[0].coin,row[0].day)==(x.coin,x.day) for row,x in zip(kept,data.itertuples(),strict=True))
    return list(zip(kept,data.itertuples()))

def exit_at(row,s,t,bp,slip):
    if s==-1:return custom(row,t,bp,slip)
    curve,m=leg(row,s,bp,slip)
    if t>=120 or m['hour']<t:
        return curve,m,'stop' if m['hour']<120 else 'expiry'
    order,b,f,*_=row
    x=b[t,0]/order.entry
    fee=bp/10000
    if m['hour']==t and (x<=.90 or x-1-f[t]-fee*(1+x)<=-.10):
        return curve,m,'stop'
    m=dict(hour=t,price=250*(x-1),credit=-250*f[t],fees=250*fee*(1+x))
    m['net']=m['price']+m['credit']-m['fees']
    return np.r_[curve[:t],m['net']],m,'warning'

def trade(row,x,rule,bp,slip):
    s=x.side
    t=min(x.guard,x.atr) if rule=='atr' else x.guard
    curve,m,why=exit_at(row,s,t,bp,slip)
    if why=='warning' and t<x.guard:why='atr'
    parts=0
    if rule=='thirds' or rule==('only_long' if s==1 else 'only_short'):
        curves=[curve]
        reports=[m]
        for trigger in (.1,.2):
            hits=np.flatnonzero(s*row[1][:119,0]>=s*row[0].entry*(1+s*trigger)-1e-12*row[0].entry)
            fill=int(hits[0])+1 if len(hits) else 120
            if fill<t:
                a,r,reason=exit_at(row,s,fill,bp,slip)
                parts+=int(reason=='warning')
            else:a,r=curve,m
            curves.append(np.pad(a,(0,len(curve)-len(a)),mode='edge'))
            reports.append(r)
        curve=np.mean(curves,axis=0)
        m=dict(hour=m['hour'],**{k:sum(r[k] for r in reports)/3 for k in ('price','credit','fees','net')})
    return row[0],row[-1],curve,dict(**m,reason=why,side=s,parts=parts,bucket=x.bucket)

def evaluate(items):
    runs=[]
    summary=[]
    groups=[]
    for rule in RULES:
        for bp,slip in [(7,0),(14,0),(14,50)]:
            trades=[trade(row,x,rule,bp,slip) for row,x in items]
            for scope in ('all','deep'):
                subset=[i for i in trades if scope=='all' or i[-1]['bucket']=='deep']
                for omit in (False,True):
                    z,_,stats=account(subset,omit,bp,120)
                    stats.update(stops=sum(z.reason=='stop'),atr=sum(z.reason=='atr'),
                                 warnings=sum(z.reason=='warning'),partial=sum(z.parts>0))
                    runs.append(dict(scope=scope,rule=rule,bp=bp,slip=slip,omit=omit,**stats))
                    if not omit and scope=='all':
                        for (bucket,side),g in z.groupby(['bucket','side']):
                            groups.append(dict(rule=rule,bp=bp,slip=slip,bucket=bucket,side=side,n=len(g),net=g.net.sum()))
                    if not omit and bp==7:
                        save(z,scope+'_'+rule)
                        if scope=='all' and rule=='switch':
                            ref=pd.read_csv('../m1570/ledger_switch.csv')
                            pd.testing.assert_frame_equal(z[ref.columns],ref,check_exact=False,atol=1e-7)
    table=pd.DataFrame(runs)
    for (scope,rule),frame in table.groupby(['scope','rule'],sort=False):
        z=pd.read_csv(scope+'_'+rule+'.csv')
        ctrl=pd.read_csv(scope+'_switch.csv')
        normal,no25,double,_,harsh,stress=list(frame.itertuples())
        summary.append(dict(scope=scope,rule=rule,n=len(z),net=normal.net,dd=normal.dd,
            double=double.net,harsh=harsh.net,ex2025=no25.net,stress=stress.ex5,
            year2026=z.net[z.day.str.startswith('2026')].sum(),long_n=sum(z.side==1),
            long_net=z.net[z.side==1].sum(),short_net=z.net[z.side==-1].sum(),
            **concentration(z.net.tolist()),**interval(ctrl,z,scope=='all' and rule in ('thirds','atr'))))
    save(table,'runs')
    save(pd.DataFrame(summary),'summary')
    save(pd.DataFrame(groups),'buckets')

if __name__=='__main__':
    rows,_=base(*map(Path,sys.argv[1:]))
    evaluate(prepare(rows))
