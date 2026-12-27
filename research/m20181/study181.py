"""Research only. Fixed rules #2965, UTC, prices on opening grid."""
from collections import defaultdict
from pathlib import Path
from statistics import mean,median
import csv,math,sys
import engine,replay,risk51,rotation161
from engine import save,day
from gate96 import metrics
from entry141 import stress
from trades81 import rounded

Q,D=risk51.Q,risk51.DAY


def valid(x):
    return type(x) in (float,int) and math.isfinite(x) and x>0


def hurdle(prices,bp):
    if len(prices)!=21 or bp not in (7,14) or not all(map(valid,prices)):
        return None
    return mean((b-a)/a for a,b in zip(prices,prices[1:]))


def observe(p,t,bp):
    prices=[p.get(t-Q-i*D) for i in range(20,-1,-1)]
    score=hurdle(prices,bp)
    return prices,score,score is not None and score>2*bp/10000


def rv(p,end):
    v=[p.get(end-i*Q) for i in range(96,-1,-1)]
    if not all(map(valid,v)):
        return None
    return 100*math.sqrt(math.fsum(math.log(b/a)**2 for a,b in zip(v,v[1:])))


def movement(p,t):
    after=[100*(p[t+i*Q]/p[t]-1) for i in range(1,97)]
    return dict(pre=rv(p,t-Q),post=rv(p,t+D),high=max(after),low=min(after),gross=after[-1])


def aggregate(details):
    groups=defaultdict(list)
    for x in details:
        groups[x['era'],x['bp']].append(x)
        if x['season']:
            groups[str(day(x['entry']).year),x['bp']].append(x)
    for (period,bp),g in sorted(groups.items()):
        keep=[x for x in g if x['keep']]
        skip=[x for x in g if not x['keep']]
        total=lambda items: math.fsum(x['net'] for x in items)
        yield dict(period=period,bp=bp,n=len(g),missing=sum(x['score'] is None for x in g),
                   kept=len(keep),caught=sum(x['net']<0 for x in skip),
                   missed_wins=sum(x['net']>0 for x in skip),all_net=total(g),kept_net=total(keep),
                   delta=-total(skip),kept_mean=total(keep)/len(keep) if keep else None)


def seasonal(details):
    for bp in (7,14):
        for y in rotation161.YEARS:
            g=[x for x in details if x['season'] and x['bp']==bp and day(x['entry']).year==y]
            row=dict(year=y,bp=bp,n=len(g),cost=math.fsum(x['cost'] for x in g),
                     funding=math.fsum(x['funding'] for x in g),net=math.fsum(x['net'] for x in g))
            for k in ('pre','post','high','low','gross'):
                v=[x[k] for x in g if x[k] is not None]
                row[k+'_n']=len(v)
                row[k+'_mean']=mean(v)
                row[k+'_median']=median(v)
            yield row


def passes(net,base,ex5,exw,dd):
    return net>base and min(net,ex5,exw)>0 and 0<=dd<15


def run(root,terms,out):
    with (Path(__file__).resolve().parent.parent/'m20141/scores.csv').open() as f:
        ref={(x['era'],int(x['bp']),x['model']):x for x in csv.DictReader(f)}
    details,scores=[],[]
    for original in engine.inputs(terms):
        era,bp,algo,long,changes=original
        fixed=engine.simulate(*original,'fixed')[0]
        live={(r['sleeve'],r['entry']) for r in fixed}
        algo=[x for x in algo if ('algo',x[0]) in live]
        long=[x for x in long if ('long',x[0]) in live]
        allowed=[]
        for row in long:
            t,end,r7,r14,s=row
            p,r=risk51.path(root,era,s,t,end)
            values,score,keep=observe(p,t,bp)
            if keep:
                allowed.append(row)
            if end-t!=D or t%Q:
                raise ValueError('grid')
            _,net,cost,carry=list(risk51.mark(p,r,t,end,100,bp))[-1]
            if abs(net-100*(r7 if bp==7 else r14))>1e-6:
                raise ValueError('reconciliation')
            details.append(dict(era=era,bp=bp,entry=t,symbol=s,season=era=='OKX' and rotation161.eligible(day(t)),
                                score=score,keep=keep,cost=cost,funding=carry,net=net,**movement(p,t)))
        case=era,bp,algo,allowed,changes
        rows=replay.book(case,'fixed',{},{},{})
        if {(x['entry'],x['symbol']) for x in rows if x['sleeve']=='long'}!={(x[0],x[-1]) for x in allowed}:
            raise ValueError('entry selection')
        save(out/f'hurdle_{era}_{bp}.csv',rows)
        base=float(ref[era,bp,'fixed']['net'])
        for name in ('fixed','defensive','defensive_cash_below','hurdle'):
            if name=='hurdle':
                v=metrics(root,era,bp,name,'pair',rows)
                v['without5entries']=stress(rows)
            else:
                v=ref[era,bp,name]
            vals={k:float(v[k]) for k in ('net','cost','funding','dd15_pct','without5weeks','without5entries')}
            scores.append(dict(era=era,bp=bp,model=name,longs=int(v['longs']),missing=int(v['missing']),
                               **vals,delta=vals['net']-base,passed=passes(vals['net'],base,vals['without5entries'],
                                                                     vals['without5weeks'],vals['dd15_pct'])))
    if len(details)!=644 or sum(r['season'] for r in details)!=300:
        raise ValueError('population')
    save(out/'detail.csv',details)
    save(out/'movement181.csv',rounded(seasonal(details)))
    save(out/'hurdle186.csv',rounded(aggregate(details)))
    save(out/'final196.csv',rounded(scores))


if __name__=='__main__':
    run(*map(Path,sys.argv[1:]))
