"""Frozen first-event rules and dynamic remainder on M19.140 replay."""
import sys
import json
from pathlib import Path
from history import guard,M
from switch130 import inputs, simulate, PERIODS, DAY
from study145 import account, qualifies
from exits140 import paths, plan
from weeks import summarize, top5, weekly
from portfolio120 import write
from phase130 import LABELS

MODES=('adaptive','recovery','equal','equal_recovery')
NEW=('146','147','148','149')


def sell(rule,flags):
    a,b,c=flags
    if rule=='146':
        return not a
    if rule=='147':
        return b
    if rule=='148':
        return not (a or c)
    raise ValueError('unknown exit rule')


def observations(root,longs,detail):
    from features150 import inputs as snapshots,flags
    guard()
    weak={(r['signal'],k):r[f'weak{k}'] for r in detail for k in (60,120,180)}
    first={}
    for entry,*_ in longs:
        t=entry-5*M
        guard(t+720*M)
        bars=json.loads((root/f'm195/paths/{t}.json').read_bytes())
        k=plan('protect',t,bars,{},weak)
        if k is not None:
            first[entry]=t+k*M
    times=set(first.values())
    times.update(r['signal']+k*M for r in detail if r['exit_half'] for k in (240,300,360,420))
    data=snapshots(sorted(times),root)
    return first,data,{t:flags(*x) for t,x in data.items()}


def variants(changes,first,flags):
    result={'base':('base',{}),'protect':('protect',changes),
            'half':('half',changes),'149':('half',changes)}
    if set(first)!={t for t,r,bp in changes if r=='protect'}:
        raise ValueError('event mismatch')
    for rule in NEW[:3]:
        result[rule]=('protect',{key:v for key,v in changes.items()
                       if key[1]=='protect' and sell(rule,flags[first[key[0]]])})
    return result


def diagnosis(longs,phase,first,data,flags,changes):
    _,audit=simulate(longs,[],phase,14,'adaptive')
    rows=[]
    for a in audit:
        t=a['entry']
        if t not in first:
            continue
        d=first[t]
        v0,b0,v1,b1,r,prev,now=data[d]
        A,B,C=flags[d]
        early,ret=changes[t,'protect',14]
        if not d<early<a['exit']:
            raise ValueError('execution order')
        diff=a['notional']*ret-a['pnl']
        rows.append(dict(entry=t,decision=d,k=(d-t)//M+5,phase=a['phase'],
                         buy_prev=b0/v0,buy_now=b1/v1,move=r,prior=sum(x>0 for x in prev),
                         breadth=sum(x>0 for x in now),A=A,B=B,C=C,
                         early=early,adaptive=a['exit'],early_minus_hold=diff))
    groups=[]
    for p,start,stop in PERIODS[:2]+PERIODS[-1:]:
        for label in ('all',*LABELS):
            sub=[r for r in rows if start<=r['entry']<stop and label in ('all',r['phase'])]
            for rule in ('protect',*NEW[:3]):
                sold=[r['early_minus_hold'] for r in sub if rule=='protect' or
                      sell(rule,(r['A'],r['B'],r['C']))]
                groups.append(dict(period=p,phase=label,rule=rule,events=len(sub),sold=len(sold),
                    helped=sum(x>0 for x in sold),delta=sum(sold),
                    without_largest=sum(sold)-max(sold,key=abs,default=0)))
    timing=[]
    for p,start,stop in PERIODS[1:2]+PERIODS[-1:]:
        for k in (60,120,180):
            for a in (True,False):
                values=[r['early_minus_hold'] for r in rows if start<=r['entry']<stop
                        and r['k']==k and r['A']==a]
                timing.append(dict(period=p,k=k,A=a,n=len(values),early_better=sum(x>0 for x in values),
                                   early_minus_hold=sum(values)))
    write('timing150.csv',timing)
    write('events150.csv',rows)
    write('phase150.csv',groups)


def run(root):
    from extend150 import extend
    longs,shorts,phase=inputs(root)
    changes,detail=paths(root,longs)
    first,data,flags=observations(root,longs,detail)
    cases=variants(changes,first,flags)
    revised=extend(root,longs,changes,flags)
    diagnosis(longs,phase,first,data,flags,changes)
    scores=[]
    for period,start,stop in PERIODS:
        left,right,alt=([r for r in rows if start<=r[0]<stop] for rows in (longs,shorts,revised))
        for bp in (7,14):
            for mode in MODES:
                original,_=simulate(left,right,phase,bp,mode)
                omit=top5(weekly(original))
                base=summarize(original,omit)
                controls={}
                for name,(rule,c) in cases.items():
                    trades,orders=account(alt if name=='149' else left,right,c,bp,mode,rule)
                    if name=='base' and trades!=original:
                        raise ValueError('control drift')
                    s=summarize(trades,omit)
                    controls[name]=(s,orders)
                    parent=('half' if name=='149' else 'protect') if name in NEW else 'base'
                    ref,prior=controls[parent]
                    scores.append(dict(period=period,bp=bp,mode=mode,rule=name,n=len(orders),
                        exits=sum(side=='long' and (t,rule,bp) in c for side,t in orders),
                        parent=parent,changed_end=sum(orders[t][-1][0]!=prior[t][-1][0]
                            for t in orders.keys() & prior.keys()),added=len(orders.keys()-prior.keys()),
                        lost=len(prior.keys()-orders.keys()),net=s['total'],dd_pct=s['dd_pct'],
                        ex5=s['own'],ex_base5=s['common'],delta_parent=s['total']-ref['total'],
                        passed=qualifies(s,base)))
    gates=[]
    for mode in MODES:
        for rule in NEW:
            tests=[r['passed'] for r in scores if r['mode']==mode and r['rule']==rule
                   and r['period'] in ('2024-26','2024-25','2026')]
            if len(tests)!=6:
                raise ValueError('incomplete gate')
            gates.append(dict(mode=mode,rule=rule,passed=sum(tests),required=6,accepted=all(tests)))
    write('scores150.csv',scores)
    write('gates150.csv',gates)


if __name__=='__main__':
    run(Path(sys.argv[1]))
