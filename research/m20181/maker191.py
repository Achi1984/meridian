"""M20.191–195. Strict-through sensitivity, never an observed execution."""
from collections import Counter
import csv
import json
from math import fsum, isfinite, isclose
from pathlib import Path
import sys
import rotation161 as r


def bounds(values,k):
    v=list(values)
    if type(k) is not int or not 0<=k<=len(v):
        raise ValueError('count')
    if not all(type(x) in (float,int) and isfinite(x) for x in v):
        raise ValueError('pnl')
    v.sort()
    return fsum(v[:k]), fsum(v)*k/len(v) if k else 0., fsum(v[len(v)-k:])


def classify(limit,opening,low):
    if not all(0<x<float('inf') for x in (limit,opening,low)) or low>opening:
        raise ValueError('prices')
    if limit>=opening:
        return 'skip'
    if low==limit:
        return 'touch'
    return 'cross' if low<limit else 'above'


def execution(root,rows,bp):
    bars={}
    for s in {x['symbol'] for x in rows}:
        needed={x['entry']-offset for x in rows if x['symbol']==s for offset in (0,r.risk51.Q)}
        path=root/('m193' if s=='ETH' else 'm195transfer')/(s+'.json')
        for b in json.loads(path.read_bytes())['bars']:
            if b['time'] not in needed:
                continue
            key=s,b['time']
            if key in bars or not b['volume']>0:
                raise ValueError('bar')
            bars[key]=b
    for x in rows:
        t,s=x['entry'],x['symbol']
        limit=bars[s,t-r.risk51.Q]['close']
        b=bars[s,t]
        state=classify(limit,b['open'],b['low'])
        pnl=None
        if state=='cross':
            end=t+r.risk51.DAY
            prices,rates=r.risk51.path(root,'OKX',s,t,end)
            units=100/limit
            gross=units*(prices[end]-limit)
            cost=(100+units*prices[end])*bp/10000
            funding=x['funding']*b['open']/limit
            pnl=gross-cost+funding
            p={i:prices[i] for i in range(t,end+1,r.risk51.Q)}
            p[t]=limit
            mark=list(r.risk51.mark(p,rates,t,end,100,bp))[-1][1]
            if not isclose(mark,pnl,abs_tol=1e-8,rel_tol=0):
                raise ValueError('accounting')
        yield x,state,pnl


def run(root,prev,btc,out):
    summary=[]
    scenarios=[]
    fills=[]
    for bp in (7,14):
        rows=list(r.sample(root,prev,r.replay.load_btc(btc),bp))
        if len(rows)!=150:
            raise ValueError('coverage')
        results=list(execution(root,rows,bp))
        for year in r.YEARS:
            group=[(x,state,p) for x,state,p in results if x['year']==year]
            counts=Counter(state for _,state,_ in group)
            ref=fsum(x['net'] for x,_,_ in group)
            subset=fsum(x['net'] for x,state,_ in group if state=='cross')
            for discount in (0,2):
                v=[]
                for x,state,p in group:
                    if state=='cross':
                        net=p+discount/100
                        fills.append(dict(year=year,bp=bp,discount=discount,net=net,
                                          symbol=x['symbol'],entry=x['entry']))
                        v.append(net)
                for k in range(len(v)+1):
                    worst,expected,best=bounds(v,k)
                    scenarios.append(dict(year=year,bp=bp,discount=discount,cross=len(v),
                                          fills=k,worst=worst,expected=expected,best=best))
                lower=bounds(v,len(v)//2)
                upper=bounds(v,(len(v)+1)//2)
                half=[(a+b)/2 for a,b in zip(lower,upper)]
                summary.append(dict(year=year,bp=bp,discount=discount,n=len(group),
                                    skip=counts['skip'],above=counts['above'],touch=counts['touch'],
                                    cross=len(v),taker_all=ref,taker_cross=subset,
                                    half_worst=half[0],half_expected=half[1],half_best=half[2],
                                    full=fsum(v),delta_full=fsum(v)-ref))
    r.save(out/'maker191.csv',r.rounded(summary))
    r.save(out/'fills.csv',fills)
    r.save(out/'bounds194.csv',r.rounded(scenarios))


if __name__=='__main__':
    run(*map(Path,sys.argv[1:]))
