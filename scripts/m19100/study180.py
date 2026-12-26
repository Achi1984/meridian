"""M19.171–175. Isolated simultaneous ledger. No retrospective weekly filtering."""
from collections import defaultdict
import math
from pathlib import Path
import sys
import csv
from history import guard
from study155 import prepare,decision,replay,PERIODS,write,summarize,weekly,top5,qualifies
from study170 import frozen

from phase130 import DAY,phases

SLEEVES=('algo','long','sideways')
WEIGHTS={'algo':(1,0,0),'long':(0,1,0),'sideways':(0,0,1),
         'algo_long':(.5,.5,0),'combined':(.5,.25,.25),
         'breadth':(0,1,0),'volume':(0,1,0),'both':(0,1,0),'dynamic':(1,1,0)}


def targets(mode,info):
    b,v=info['b'],info['v']
    if mode=='dynamic':
        w=.25*(int(b)+int(v))
        return 1-w,w,0
    if mode in ('breadth','volume','both'):
        return 0,float({'breadth':b,'volume':v,'both':b and v}[mode]),0
    return WEIGHTS[mode]


def budget(cap,weight,sigma,held,fee,limited):
    used=math.fsum(pos[1] for pos in held.values())
    available=max(0.,min(cap*weight,cap-used))/(1+fee)
    if not limited:
        return available
    if not 0<=sigma<math.inf:
        raise ValueError('volatility')
    if not sigma:
        return available
    risk=math.fsum(reserve*vol/(1+fee) for _,reserve,vol in held.values())
    return min(available,cap*weight*.02/sigma,max(0.,cap*.02-risk)/sigma)


def ledger(streams,changes,bp,mode,features,limited):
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
            symbol,reserve,vol=held[sleeve]
            cash+=pnl
            realized.append((t,pnl))
            journal.append(dict(entry=entry,exit=t,sleeve=sleeve,symbol=symbol,size=size,pnl=pnl))
            if last:
                del held[sleeve]
            else:
                held[sleeve]=(symbol,reserve-size*(1+fee),vol)
        for sleeve,row in sorted(entries[t]):
            if sleeve in held:
                continue
            symbol='ALGO' if sleeve=='algo' else row[4]
            if any(s==symbol for s,_,_ in held.values()):
                conflicts+=1
                continue
            cap=min(1000.,cash)
            if cap<=0:
                raise ValueError('insolvent')
            used=math.fsum(a for _,a,_ in held.values())
            info=features[t//DAY*DAY]
            w=targets(mode,info)[SLEEVES.index(sleeve)]
            sigma=info['sigma'][symbol]
            size=budget(cap,w,sigma,held,fee,limited)
            if sleeve=='algo':
                lots=math.floor(size/row[4]/10)
                size=lots*10*row[4]
            if size<=1e-9:
                continue
            held[sleeve]=(symbol,size*(1+fee),sigma)
            if limited and math.fsum(a*v/(1+fee) for _,a,v in held.values())>cap*.02+1e-7:
                raise ValueError('risk budget')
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
    import features180,sideways180,daily175,attribution180
    frozen(root)
    groups,_,_,decisions,prices,_=prepare(root)
    longs,_,_=daily175.signals(root)
    phase=phases(root)
    features=features180.features(root)
    if check:
        check(features)
    full=dict(algo=groups['ALGO'],long=longs,sideways=sideways180.signals(root,phase))
    attribution180.run(root,longs,phase)
    scores,gates,activity=[],[],[]
    original={(r['period'],int(r['bp']),r['mode']):r for r in
        csv.DictReader(Path(__file__).with_name('scores175.csv').read_text().splitlines())}
    for t,end,r7,r14,symbol in longs:
        info=features[t//DAY*DAY]
        activity.append(dict(entry=t,symbol=symbol,b=info['b'],v=info['v'],
            positive=sum(x>0 for x in info['returns']),vol_ratio=math.fsum(info['ratios'])/5,
            sigma=info['sigma'][symbol],long_weight=targets('dynamic',info)[1],unit14=r14))
    for period,start,stop in PERIODS:
        streams={s:[r for r in rows if start<=r[0]<r[1]<stop] for s,rows in full.items()}
        for bp in (7,14):
            changes={}
            for t,*_ in streams['algo']:
                k,f=decision(*decisions['ALGO',t],153)
                if f:
                    changes[t]=(*prices['ALGO',t,bp,f],f)
            books={(lim,m):ledger(streams,changes,bp,m,features,lim)
                   for lim in (False,True) for m in WEIGHTS}
            for (lim,m),(trades,j,n,conflicts) in books.items():
                ref='long' if m in ('breadth','volume','both') else 'algo'
                controls=[(lim,ref),(lim,'algo_long'),(False,'algo'),(False,'algo_long')]
                tests=[]
                for name in controls:
                    baseline=books[name][0]
                    omit=top5(weekly(baseline))
                    s=summarize(trades,omit)
                    tests.append((s,qualifies(s,summarize(baseline,omit))))
                s=tests[0][0]
                if not lim and m in ('algo','long','algo_long'):
                    prev=original[period,bp,m]
                    if n!=int(prev['n']) or any(abs(float(prev[k])-s[field])>1e-6 for k,field in
                        [('net','total'),('dd_pct','dd_pct'),('ex5','own')]):
                        raise ValueError('control drift')
                scores.append(dict(period=period,bp=bp,limited=lim,mode=m,n=n,conflicts=conflicts,
                    net=s['total'],dd_pct=s['dd_pct'],ex5=s['own'],ref=ref,
                    ex_ref5=s['common'],ex_equal5=tests[1][0]['common'],pass_ref=tests[0][1],
                    pass_equal=tests[1][1],vs_original_algo=tests[2][1],vs_original_equal=tests[3][1],
                    **{a:math.fsum(r['pnl'] for r in j if r['sleeve']==a) for a in SLEEVES}))
    for lim in (False,True):
        for mode in WEIGHTS:
            rows=[r for r in scores if r['limited']==lim and r['mode']==mode and
                  r['period'] in ('2024-26','2024-25','2026')]
            if len(rows)!=6:
                raise ValueError('gate')
            gates.append(dict(limited=lim,mode=mode,ref=rows[0]['ref'],
                **{k:sum(r[k] for r in rows) for k in ('pass_ref','pass_equal','vs_original_algo','vs_original_equal')},
                accepted=all(r['vs_original_algo'] and r['vs_original_equal'] for r in rows)))
    write('scores180.csv',scores)
    write('gates180.csv',gates)
    write('signals180.csv',activity)


if __name__=='__main__':
    run(Path(sys.argv[1]))
