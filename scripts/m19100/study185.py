"""Research only. Reuse unchanged execution and admission rules."""
import csv
from collections import defaultdict
from pathlib import Path
import sys
import study180 as core
from phase130 import DAY, LABELS, phases
from history import guard
from portfolio120 import write


def alloc(slow,fast,rule):
    if slow not in LABELS or fast not in LABELS or rule not in (183,184):
        raise ValueError('phase or rule')
    active=rule==183 or slow==fast
    long=.5 if active and slow=='bull' else 0.
    side=.5 if active and slow=='sideways' else 0.
    return .5,long,side,.5-long-side


def route(streams,slow,fast,rule):
    # The two mutually exclusive satellite candidates share a single 50% slot.
    rows=[]
    for idx,key in enumerate(('long','sideways'),1):
        for row in streams[key]:
            d=row[0]//DAY*DAY
            if alloc(slow[d],fast[d],rule)[idx]:
                rows.append(row)
    if len(set(r[0] for r in rows))!=len(rows):
        raise ValueError('duplicate satellite')
    return sorted(rows)


def evaluate(period,bp,streams,changes,features,slow,fast,limits):
    variants={m:(m,streams) for m in ('algo','long','algo_long','combined')}
    for rule in (183,184):
        variants[str(rule)]=('algo_long',dict(algo=streams['algo'],long=route(streams,slow,fast,rule)))
    variants['181']=('long',dict(long=route(dict(long=streams['long'],sideways=[]),slow,fast,183)))
    books={(lim,k):core.ledger(v,changes,bp,m,features,lim)
           for k,(m,v) in variants.items() for lim in limits}
    for (lim,k),(trades,j,n,c) in books.items():
        row=dict(period=period,bp=bp,limited=lim,mode=k,n=n,conflicts=c)
        for ref in ('algo','algo_long','long','combined'):
            base=books[False,ref][0]
            omitted=core.top5(core.weekly(base))
            s=core.summarize(trades,omitted)
            row.update(net=s['total'],dd_pct=s['dd_pct'],ex5=s['own'])
            row['ex5_'+ref]=s['common']
            row['pass_'+ref]=core.qualifies(s,core.summarize(base,omitted))
        yield row


def recent(root,slow,fast):
    import features180,sideways180,daily175
    core.frozen(root)
    if any(slow[t]!=p for t,p in phases(root).items()):
        raise ValueError('phase drift')
    groups,_,_,decisions,prices,_=core.prepare(root)
    features=features180.features(root)
    full=dict(algo=groups['ALGO'],long=daily175.signals(root)[0],sideways=sideways180.signals(root,slow))
    old={(r['period'],int(r['bp']),r['limited'],r['mode']):r for r in
         csv.DictReader(Path(__file__).with_name('scores180.csv').read_text().splitlines())}
    for period,start,stop in core.PERIODS:
        streams={s:[r for r in rows if start<=r[0]<r[1]<stop] for s,rows in full.items()}
        for bp in (7,14):
            changes={}
            for t,*_ in streams['algo']:
                _,f=core.decision(*decisions['ALGO',t],153)
                if f:
                    changes[t]=(*prices['ALGO',t,bp,f],f)
            for row in evaluate(period,bp,streams,changes,features,slow,fast,(False,True)):
                if not row['mode'].isdigit():
                    ref=old[period,bp,str(row['limited']),row['mode']]
                    for key in ('n','net','dd_pct','ex5','conflicts'):
                        if str(row[key])!=ref[key] and not (row[key] is None and not ref[key]):
                            if abs(row[key]-float(ref[key]))>1e-6:
                                raise ValueError(('control drift',period,key))
                yield row


def gates(rows):
    for lim in (False,True):
        for k in ('181','183','184'):
            sample=[r for r in rows if r['period'] in ('2024-26','2024-25','2026')
                    and r['limited']==lim and r['mode']==k]
            if len(sample)!=6:
                raise ValueError('incomplete')
            counts={ref:sum(r['pass_'+ref] for r in sample) for ref in ('algo','algo_long','long','combined')}
            yield dict(limited=lim,mode=k,**counts,accepted=counts['algo']==counts['algo_long']==6)


def run(root):
    guard()
    import phases185
    slow,fast=phases185.build(root)
    phases185.report(slow,fast)
    rows=list(recent(root,slow,fast))
    write('scores185.csv',rows)
    write('gates185.csv',list(gates(rows)))


def early(root,slow,fast):
    import historical185 as hist, early170, study165
    algo,features,prices=early170.panel(root)
    longs,sides=hist.signals(root,slow)
    # No volatility sizing in the early test. Sigma never affects uncapped size.
    empty=defaultdict(lambda:dict(b=False,v=False,sigma=defaultdict(float)))
    boundary=1672531200000
    start=hist.START+28*DAY
    for label,a,b in [('2022-23',start,hist.END),('2022',start,boundary),('2023',boundary,hist.END)]:
        def within(rows):
            return [r for r in rows if a<=r[0]<r[1]<b]
        for bp in (7,14):
            left,changes=study165.terms(within(algo),'ALGO',features,prices,bp,'153',set())
            streams=dict(algo=left,long=within(longs),sideways=within(sides))
            yield from evaluate(label,bp,streams,changes,empty,slow,fast,(False,))


if __name__=='__main__':
    import phases185
    root=Path(sys.argv[1])
    run(root)
    write('early185.csv',list(early(root,*phases185.build(root))))
