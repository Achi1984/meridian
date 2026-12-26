"""M19.171–175. Isolated simultaneous ledger. No retrospective weekly filtering."""
from collections import defaultdict
import math
from pathlib import Path
import sys
import csv
from history import guard
from study155 import prepare,decision,replay,PERIODS,write,summarize,weekly,top5,qualifies
from study170 import frozen

SLEEVES=('algo','long','short')
WEIGHTS={'algo':(1,0,0),'long':(0,1,0),'short':(0,0,1),'reserve':(.5,0,0),
         'algo_long':(.5,.5,0),'algo_short':(.5,0,.5),'combined':(.5,.25,.25)}


def ledger(streams,changes,bp,mode):
    guard()
    if bp not in (7,14):
        raise ValueError('cost')
    weights=dict(zip(SLEEVES,WEIGHTS[mode]))
    entries,exits=defaultdict(list),defaultdict(list)
    for sleeve,rows in streams.items():
        if not weights[sleeve]:
            continue
        for row in rows:
            t,end=row[:2]
            guard(end)
            if not 0<t<end:
                raise ValueError('timing')
            entries[t].append((sleeve,row))
            entries[end]
            if sleeve=='algo' and t in changes:
                entries[changes[t][0]]
    fee=bp/10000
    cash=1000.
    held,realized,journal={},[],[]
    n=conflicts=0
    for t in sorted(entries):
        for sleeve,size,pnl,last,entry in sorted(exits[t]):
            symbol,reserve=held[sleeve]
            cash+=pnl
            realized.append((t,pnl))
            journal.append(dict(entry=entry,exit=t,sleeve=sleeve,symbol=symbol,size=size,pnl=pnl))
            if last:
                del held[sleeve]
            else:
                held[sleeve]=(symbol,reserve-size*(1+fee))
        for sleeve,row in sorted(entries[t]):
            if sleeve in held:
                continue
            symbol='ALGO' if sleeve=='algo' else row[4]
            if any(s==symbol for s,_ in held.values()):
                conflicts+=1
                continue
            cap=min(1000.,cash)
            if cap<=0:
                raise ValueError('insolvent')
            used=math.fsum(a for _,a in held.values())
            size=max(0.,min(cap*weights[sleeve],cap-used))/(1+fee)
            if sleeve=='algo':
                lots=math.floor(size/row[4]/10)
                size=lots*10*row[4]
            if size<=1e-9:
                continue
            held[sleeve]=(symbol,size*(1+fee))
            if used+held[sleeve][1]>cap+1e-7:
                raise ValueError('budget')
            n+=1
            if sleeve=='algo' and t in changes:
                early,ret,f=changes[t]
                if not t<early<row[1] or f not in (.5,1.):
                    raise ValueError('invalid sale')
                sold=lots//2*10*row[4] if f==.5 else size
                if sold:
                    exits[early].append((sleeve,sold,sold*ret,sold==size,t))
                    size-=sold
            if size:
                exits[row[1]].append((sleeve,size,size*row[2 if bp==7 else 3],True,t))
    if held or abs(cash-1000-math.fsum(x for _,x in realized))>1.e-7:
        raise ValueError('settlement')
    return realized,journal,n,conflicts


def run(root,check=None):
    from daily175 import signals
    from dependence175 import compare
    import context175
    frozen(root)
    groups,_,_,decisions,prices,_=prepare(root)
    longs,shorts,audit=signals(root)
    if check:
        check(audit)
    full=dict(algo=groups['ALGO'],long=longs,short=shorts)
    scores,dep,journals,stress=[],[],[],[]
    for period,start,stop in PERIODS:
        streams={s:[r for r in rows if start<=r[0]<r[1]<stop] for s,rows in full.items()}
        for bp in (7,14):
            changes={}
            for t,*_ in streams['algo']:
                k,f=decision(*decisions['ALGO',t],153)
                if f:
                    changes[t]=(*prices['ALGO',t,bp,f],f)
            books={name:ledger(streams,changes,bp,name) for name in WEIGHTS}
            ref=books['algo'][0]
            if ref!=replay(streams['algo'],[],changes,bp,'adaptive','ALGO')[0]:
                raise ValueError('M19.153 ledger drift')
            omit=top5(weekly(ref))
            base=summarize(ref,omit)
            reserve=summarize(books['reserve'][0],omit)
            union=set(omit)|set(top5(weekly(books['long'][0])))
            for name,(trades,journal,n,conflicts) in books.items():
                if name in ('algo','long','algo_long','combined'):
                    stress.append(dict(period=period,bp=bp,mode=name,removed=len(union),
                        outside_both=summarize(trades,union)['common']))
                s=summarize(trades,omit)
                scores.append(dict(period=period,bp=bp,mode=name,n=n,conflicts=conflicts,
                    weeks=s['weeks'],net=s['total'],dd_pct=s['dd_pct'],ex5=s['own'],ex_algo5=s['common'],
                    delta_reserve=s['total']-reserve['total'],passed=qualifies(s,base),
                    **{a:math.fsum(j['pnl'] for j in journal if j['sleeve']==a) for a in SLEEVES}))
                if period=='2024-26' and bp==14 and name=='combined':
                    journals=journal
            if period=='2024-26' and bp==14:
                context175.run(root,ref)
            for pair in compare({a:books[a][0] for a in SLEEVES},start,stop):
                dep.append(dict(period=period,bp=bp,**pair))
    gates=[]
    for name in ('algo_long','algo_short','combined'):
        tests=[r['passed'] for r in scores if r['mode']==name and r['period'] in ('2024-26','2024-25','2026')]
        if len(tests)!=6:
            raise ValueError('gate')
        gates.append(dict(mode=name,passed=sum(tests),required=6,accepted=all(tests)))
    write('stress175.csv',stress)
    write('scores175.csv',scores)
    write('dependence175.csv',dep)
    write('gates175.csv',gates)
    write('journal175.csv',journals)


if __name__=='__main__':
    run(Path(sys.argv[1]))
