"""M19.141–145 offline. Reuse M19.140 replay, changing only eligibility."""
import sys
import math
from pathlib import Path
from history import guard
from phase130 import LABELS, DAY
from switch130 import inputs, simulate, PERIODS
from exits140 import paths, replay
from weeks import summarize, top5, weekly
from portfolio120 import write

CASES=[('base','all')]+[(rule,p) for rule in ('half','protect') for p in ('all',*LABELS)]


def eligible(changes,phase,label):
    if label not in ('all',*LABELS):
        raise ValueError('phase')
    return {key:v for key,v in changes.items()
            if label=='all' or phase[key[0]//DAY*DAY]==label}


def account(left,right,changes,bp,mode,rule):
    if mode=='equal':
        # Reuse the two-slot ledger with the Recovery filter disabled.
        left=[(*r[:5],True) for r in left]
        mode='equal_recovery'
    return replay(left,right,changes,bp,mode,rule)


def qualifies(s,b):
    return (s['own'] is not None and b['own'] is not None and
            s['own']>max(0,b['own']) and s['common']>0 and s['total']>0
            and s['total']>=.9*b['total'] and s['dd_pct']<=b['dd_pct'])


def pnl(parts):
    return math.fsum(p for ts,size,p in parts)


def decompose(rows,baseline,orders):
    fixed=math.fsum(r['delta'] for r in rows)
    promoted=math.fsum(pnl(orders[k]) for k in orders.keys()-baseline.keys())
    lost=-math.fsum(pnl(baseline[k]) for k in baseline.keys()-orders.keys())
    sizing=math.fsum(pnl(orders[k])-pnl(baseline[k]) for k in orders.keys() & baseline.keys())-fixed
    values=[r['delta'] for r in rows]
    largest=max(values,key=abs,default=0.)
    return dict(n=len(rows),helped=sum(v>0 for v in values),
                **{k:math.fsum(r[k] for r in rows) for k in ('price','fees','funding')},
                fixed=fixed,largest=largest,without_largest=fixed-largest,
                promoted=promoted,displaced=lost,sizing=sizing,
                difference=fixed+promoted+lost+sizing)


def run(root):
    from attribution145 import explain
    from diversify145 import compare
    guard()
    longs,shorts,phase=inputs(root)
    changes,_=paths(root,longs)
    scores,detail,causes,mixes=[],[],[],[]
    for period,start,stop in PERIODS:
        left,right=([r for r in rows if start<=r[0]<stop] for rows in (longs,shorts))
        for bp in (7,14):
            for mode in ('adaptive','recovery','equal','equal_recovery'):
                original,_=simulate(left,right,phase,bp,mode)
                omit=top5(weekly(original))
                base=summarize(original,omit)
                for rule,label in CASES:
                    c=eligible(changes,phase,label)
                    trades,orders=account(left,right,c,bp,mode,rule)
                    if rule=='base':
                        if trades!=original:
                            raise ValueError('control drift')
                        baseline=orders
                    s=summarize(trades,omit)
                    key=dict(period=period,bp=bp,mode=mode,rule=rule,phase=label)
                    scores.append(dict(**key,n=len(orders),changed=sum(side=='long' and (t,rule,bp) in c
                        for side,t in orders),net=s['total'],dd_pct=s['dd_pct'],ex5=s['own'],
                        ex_base5=s['common'],passed=qualifies(s,base)))
                    if mode.startswith('equal'):
                        _,reserve=account(left,[],c,bp,mode,rule)
                        mix=compare(orders,reserve,start,stop)
                        if abs(mix['mix_total']-s['total'])>1e-7:
                            raise ValueError('exit outside period')
                        mixes.append(dict(**key,**mix))
                    elif rule=='protect' and label=='all':
                        rows=explain(root,left,phase,changes,bp,mode,period)
                        detail.extend(rows)
                        result=decompose(rows,baseline,orders)
                        if abs(result['difference']-s['total']+base['total'])>1e-7:
                            raise ValueError('unexplained account delta')
                        causes.append(dict(period=period,bp=bp,mode=mode,**result))
    gates=[]
    for mode in ('adaptive','recovery','equal','equal_recovery'):
        for rule,label in CASES[1:]:
            checks=[s for s in scores if s['mode']==mode and s['rule']==rule and s['phase']==label
                    and s['period'] in ('2024-26','2024-25','2026')]
            if len(checks)!=6:
                raise ValueError('missing gate')
            gates.append(dict(mode=mode,rule=rule,phase=label,passed=sum(s['passed'] for s in checks),
                              required=6,accepted=all(s['passed'] for s in checks)))
    write('gates145.csv',gates)
    write('scores145.csv',scores)
    write('mix145.csv',mixes)
    write('causes145.csv',causes)
    write('detail145.csv',detail)


if __name__=='__main__':
    run(Path(sys.argv[1]))
