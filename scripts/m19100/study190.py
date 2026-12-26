"""M19.186–190. Only vary the satellite exchange. No operational dependencies."""
from collections import defaultdict
import math
from pathlib import Path
import sys
import bridge190 as bridge
import daily175, sideways180, phases185, study185
import study180 as core
from portfolio120 import write
from history import guard

def overlap(left,right,bp):
    if bp not in (7,14):
        raise ValueError('cost')
    def key(rows):
        result={}
        for t,end,a,b,symbol in rows:
            guard(end)
            if t in result or not 0<t<end:
                raise ValueError('timing')
            result[t]=(symbol,a if bp==7 else b)
        return result
    a,b=key(left),key(right)
    both=set(a)&set(b)
    same={t for t in both if a[t][0]==b[t][0]}
    common=math.fsum(b[t][1]-a[t][1] for t in same)
    other=math.fsum(b[t][1] for t in b.keys()-same)-math.fsum(a[t][1] for t in a.keys()-same)
    return dict(okx=len(a),binance=len(b),same=len(same),different_coin=len(both-same),
                only_okx=len(a.keys()-both),only_binance=len(b.keys()-both),
                matched_delta_per_500=500*common,other_delta_per_500=500*other)


def split(streams,changes,bp,features,slow,fast):
    sat=study185.route(streams,slow,fast,183)
    data=dict(algo=streams['algo'],long=sat)
    trades,j,n,c=core.ledger(data,changes,bp,'algo_long',features,False)
    parts={'algo':[],'bull':[],'sideways':[]}
    for r in j:
        d=r['entry']//core.DAY*core.DAY
        k='algo' if r['sleeve']=='algo' else slow[d]
        parts[k].append(r['pnl'])
    return {k:math.fsum(v) for k,v in parts.items()}


def run(root):
    guard(bridge.END)
    core.frozen(root)
    slow,fast=phases185.build(root)
    groups,_,_,decisions,prices,_=core.prepare(root)
    ok=(daily175.signals(root)[0],sideways180.signals(root,slow))
    bn=bridge.signals(root,slow)
    dummy=defaultdict(lambda:dict(b=False,v=False,sigma=defaultdict(float)))
    scores,comparison,parts=[],[],[]
    for label,start,stop in core.PERIODS:
        stop=min(stop,bridge.END)
        def within(rows):
            return [r for r in rows if start<=r[0]<r[1]<stop]
        streams={venue:dict(algo=within(groups['ALGO']),long=within(x),sideways=within(y))
                 for venue,(x,y) in [('OKX',ok),('Binance',bn)]}
        for bp in (7,14):
            changes={}
            for t,*_ in streams['OKX']['algo']:
                _,f=core.decision(*decisions['ALGO',t],153)
                if f:
                    changes[t]=(*prices['ALGO',t,bp,f],f)
            for k in ('long','sideways','rotation'):
                def subset(v):
                    return study185.route(v,slow,fast,183) if k=='rotation' else v[k]
                comparison.append(dict(period=label,bp=bp,rule=k,
                    **overlap(*(subset(v) for v in streams.values()),bp)))
            for venue,v in streams.items():
                results=list(study185.evaluate(label,bp,v,changes,dummy,slow,fast,(False,)))
                scores.extend(dict(venue=venue,**r) for r in results)
                contributions=split(v,changes,bp,dummy,slow,fast)
                net=next(r['net'] for r in results if r['mode']=='183')
                if abs(math.fsum(contributions.values())-net)>1e-7:
                    raise ValueError('reconciliation')
                parts.append(dict(period=label,bp=bp,venue=venue,**contributions,net=net))
    for a,b in zip(scores[::14],scores[7::14]):
        if a['mode']!='algo' or b['mode']!='algo' or a['net']!=b['net']:
            raise ValueError('core drift')
    write('scores190.csv',scores)
    write('overlap190.csv',comparison)
    write('parts190.csv',parts)

if __name__=='__main__':
    run(Path(sys.argv[1]))
