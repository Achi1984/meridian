"""Historical research only. Registered rules #2447."""
import csv,sys
from collections import defaultdict
from math import fsum,isfinite
from pathlib import Path
from extra75 import MONTHS,EXTRA,load
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'m1470'))
from targets70 import batches,signals,permit,prior_bound,write
from run70 import index_oi,intervals
from reserve import Replay
from run55 import paired
from check1475.reference import blocks
from coin75 import attribute

RULES=('pause','oi','relative','up','down','half')


def fresh(root,coverage):
    history=defaultdict(list)
    for m in MONTHS:
        start,btc,_,_=load(root,'BTC',m)
        b,r,q={'BTC':btc},{},{}
        for c in EXTRA:
            try:
                _,bars,rates,quotes=load(root,c,m)
            except (FileNotFoundError,ValueError) as err:
                coverage.append(dict(month=m,coin=c,status=str(err)))
                continue
            b[c],r[c],q[c]=bars,rates,quotes
            coverage.append(dict(month=m,coin=c,status='ok'))
        paused={s for s in range(5) if (prior_bound(history[s]) or 0)<0}
        events=signals(b,r,q,start,m,'fresh')
        orders={i:{c:x for c,x in batch.items() if permit('pause',x,paused)}
                for i,batch in events.items()}
        yield m,start,b,r,q,orders
        for batch in events.values():
            for x in batch.values():
                if not x['conflict']:
                    history[x['score']].append((x['week'],x['net']))


def decide(a,z,v,f):
    valid=all(x is not None and isfinite(x) and x>0 for x in (a,z))
    ratio=(z-a)/v if valid and v is not None and isfinite(v) and v>0 else None
    positive=f is not None and isfinite(f) and f>0
    veto=valid and positive and z<=a
    relative=ratio is not None and positive and ratio<=-.10
    if (veto,relative)!=blocks(a,z,v,f):
        raise ValueError('independent calculation disagrees')
    return veto,relative,ratio


def keep(rule,x):
    if rule not in RULES:
        raise ValueError('unknown rule')
    if rule=='relative':
        return not x['relative']
    return not (x['blocked'] and rule in ('oi','up' if x['up'] else 'down'))


def run(roots,basket,index,coverage):
    source=fresh(roots[4],coverage) if basket=='fresh' else batches(roots,basket)
    books={(k,f):Replay('scaled_long' if k=='half' else 'long',f) for k in RULES for f in (7,14)}
    pnl={k:{} for k in books}
    records={}
    for m,start,b,r,q,orders in source:
        for i in range(97,len(b['BTC'])):
            current={}
            for c,x in orders.get(i,{}).items():
                key=(c,x['t'])
                early,late=index[key]
                v=fsum(bar[4] for bar in b[c][i-4:i])
                last=max((j for j in r[c] if j<i),default=None)
                f=r[c].get(last)
                block,relative,ratio=decide(early,late,v,f)
                if key in records:
                    raise ValueError('duplicate')
                current[c]=records[key]=dict(basket=basket,coin=c,t=x['t'],blocked=block,
                    relative=relative,ratio=ratio,up=x['btc']>0,known=ratio is not None and f is not None)
            for (k,bp),book in books.items():
                if not current and not book.open:
                    continue
                batch={c:not x['blocked'] for c,x in current.items() if keep(k,x)}
                book.step(start,i,b,r,batch)
                for c in batch:
                    if c in book.open and book.open[c][0]==i:
                        amount=book.open[c][1]
                        # Attribution only. Forward outcome is never used in orders or sizing.
                        net=paired(b[c],r[c],i,amount,'pause',book.fee)[1]
                        pnl[k,bp][c,current[c]['t']]=net
        if any(book.open for book in books.values()):
            raise ValueError('month boundary')
    weekly=[]
    with (ROOT/'m1470/weekly.csv').open() as f:
        for x in csv.DictReader(f):
            if x['basket']!=('extra' if basket=='fresh' else basket):
                continue
            w=x['week']
            vals={k+str(bp):round(a.weeks.get(w,0),6) for (k,bp),a in books.items()}
            if basket!='fresh':
                for key in ('pause7','pause14','oi7','oi14'):
                    if abs(float(x[key])-vals[key])>1.1e-6:
                        raise ValueError(('control',basket,w,key))
            weekly.append(dict(basket=basket,week=w,**vals))
    result=[]
    for (k,bp),book in books.items():
        v=[book.weeks.get(x['week'],0) for x in weekly]
        net=fsum(v)
        if (len(v)!=(206 if basket in ('old','new') else 101)
            or len(pnl[k,bp])!=book.count['trades'] or abs(net-fsum(pnl[k,bp].values()))>1e-5
            or abs(book.cash-4000-net)>1e-5):
            raise ValueError('accounting mismatch')
        ref=books['pause',bp]
        diff=[x-ref.weeks.get(w['week'],0) for x,w in zip(v,weekly)]
        lo,hi=intervals(diff) if bp==7 and k!='pause' else (None,None)
        result.append(dict(basket=basket,rule=k,bp=bp,trades=len(pnl[k,bp]),net=round(net,2),
            dd_pct=round(book.dd_pct,2),ex5=round(net-fsum(sorted(v)[-5:]),2),
            delta=round(fsum(diff),2),p05=lo,p95=hi))
    rows=[dict(**x,base=pnl['pause',7].get(t),veto=pnl['oi',7].get(t)) for t,x in records.items()]
    coins=attribute(rows)
    ratio_coins=attribute([dict(**{**x,'blocked':x['relative'],'veto':pnl['relative',7].get(t)},
                               base=pnl['pause',7].get(t)) for t,x in records.items()])
    bridge=[]
    for rule,table in [('oi',coins),('relative',ratio_coins)]:
        group=[x for x in table if x['year']=='all']
        for field in ('base_net','veto_net','delta','direct','indirect','added','resized'):
            if abs(fsum(x[field] for x in group)-fsum(x[field] for x in table if x['year']!='all'))>1e-4:
                raise ValueError('year aggregation')
        delta=fsum(x['delta'] for x in group)
        if abs(delta-(books[rule,7].cash-books['pause',7].cash))>1e-4:
            raise ValueError('coin reconciliation')
        best=sorted(group,key=lambda x:-abs(x['delta']))[:2]
        flagged=[x['base'] for x in rows if x['base'] is not None and
                 x['blocked' if rule=='oi' else 'relative']]
        bridge.append(dict(basket=basket,rule=rule,delta=round(delta,2),
            saved=round(-fsum(v for v in flagged if v<0),2),
            forfeited=round(fsum(v for v in flagged if v>0),2),
            **{k:round(fsum(x[k] for x in group),2) for k in ('direct','indirect','added','resized')},
            largest=best[0]['coin'],first=round(best[0]['delta'],2),
            second_coin=best[1]['coin'],second=round(best[1]['delta'],2),
            without_two=round(delta-fsum(x['delta'] for x in best),2)))
    segments=[]
    for regime in ('all','up','down'):
        for group in ('unknown','strong','mild','other'):
            def label(x):
                if not x['known']:
                    return 'unknown'
                return 'strong' if x['relative'] else 'mild' if x['blocked'] else 'other'
            subset=[x for x in rows if (regime=='all' or x['up']==(regime=='up')) and label(x)==group]
            filled=[x['base'] for x in subset if x['base'] is not None]
            segments.append(dict(basket=basket,phase=regime,group=group,signals=len(subset),
                booked=len(filled),wins=sum(x>0 for x in filled),net=round(fsum(filled),2)))
    return result,weekly,coins,segments,ratio_coins,bridge,set(records)


if __name__=='__main__':
    roots=list(map(Path,sys.argv[1:]))
    with (ROOT/'m1470/oi.csv').open() as f:
        previous=index_oi(csv.reader(f))
    with (Path(__file__).parent/'fresh_oi.csv').open() as f:
        new=index_oi(csv.reader(f))
    coverage=[]
    runs=[run(roots,k,previous,coverage) for k in ('old','new','extra')]
    if set.union(*(x[-1] for x in runs))!=previous.keys():
        raise ValueError('universe drift')
    runs.append(run(roots,'fresh',new,coverage))
    for j,name in enumerate(('results','weekly','coins','segments','ratio_coins','bridge')):
        write(name,[row for result in runs for row in result[j]])
    write('coverage',coverage)
