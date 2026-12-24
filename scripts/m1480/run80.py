"""M14.76–80, offline only. Fixed rules #2450."""
import csv,sys
from pathlib import Path
from collections import Counter
from itertools import product
from math import fsum,isfinite,sqrt
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'m1475'))
from run75 import fresh,batches,decide,index_oi,Replay,paired,write,intervals
from portfolio import changes
from check1480.reference import policy
from first80 import COINS

RULES=('pause','oi','mature','liquid','calm','joint','size')
NEW=RULES[2:]


def classify(days,turn,vol,btc,veto):
    def ok(x):
        return x is not None and isfinite(x)
    mature=ok(days) and days>=365
    liquid=ok(turn) and turn>=10000000
    calm=ok(vol) and vol<.05
    joint=mature and liquid and calm
    half=sum((veto,ok(btc) and btc<=0,ok(vol) and vol>=.05))>=2
    if (veto and joint,half)!=policy(days,turn,vol,btc,veto):
        raise ValueError('independent reference mismatch')
    return dict(pause=False,oi=veto,mature=veto and mature,liquid=veto and liquid,
                calm=veto and calm,joint=veto and joint,size=half),(
                'unknown' if not ok(days) else 'mature' if mature else 'young',
                'liquid' if liquid else 'thin','calm' if calm else 'volatile')


def stress(fills,weekly):
    totals=Counter()
    for c,w,v in fills:
        totals[c]+=v
    coins=sorted(totals,key=lambda c:(-totals[c],c))[:2]
    weeks=sorted(weekly,key=lambda w:(-weekly[w],w))[:5]
    residual=[v for c,w,v in fills if c not in coins]
    both=[v for c,w,v in fills if c not in coins and w not in weeks]
    return dict(top2=' '.join(coins),top5=' '.join(weeks),
                ex2=round(fsum(residual),2),
                ex5=round(fsum(v for c,w,v in fills if w not in weeks),2),
                combined=round(fsum(both),2))


def groups(basket,records,base):
    sets=[('all','all','all')]
    categories=[['young','mature'],['thin','liquid'],['calm','volatile']]
    if any(x[0][0]=='unknown' for x in records.values()):
        categories[0].append('unknown')
    for j,labels in enumerate(categories):
        for label in labels:
            sets.append(tuple(label if i==j else 'all' for i in range(3)))
    for category in sets+list(product(*categories)):
        keys=[key for key,(labels,_) in records.items()
              if all(want=='all' or want==v for want,v in zip(category,labels))]
        fills=[key for key in keys if key in base]
        veto=[key for key in fills if records[key][1]]
        keep=[key for key in fills if not records[key][1]]
        yield dict(basket=basket,age=category[0],turnover=category[1],volatility=category[2],
            signals=len(keys),coins=len({c for c,t in fills}),trades=len(fills),
            net=round(fsum(base[x][2] for x in fills),2),blocked=len(veto),
            blocked_net=round(fsum(base[x][2] for x in veto),2),
            blocked_mean=round(fsum(base[x][2] for x in veto)/len(veto),3) if veto else None,
            kept_mean=round(fsum(base[x][2] for x in keep)/len(keep),3) if keep else None)


def run(roots,basket,index,first):
    source=fresh(roots[4],[]) if basket=='fresh' else batches(roots,basket)
    books={(k,f):Replay('scaled_long' if k=='size' else 'long',f) for k in RULES for f in (7,14)}
    pnl={k:{} for k in books}
    records={}
    halves=Counter()
    for m,start,b,r,q,orders in source:
        for i in range(97,len(b['BTC'])):
            current={}
            for c,x in orders.get(i,{}).items():
                key=(c,x['t'])
                if key in records:
                    raise ValueError('duplicate')
                last=max((j for j in r[c] if j<i),default=None)
                veto=decide(*index[key],1,r[c].get(last))[0]
                vol=sqrt(fsum(v*v for v in changes(b[c],i)))
                days=(x['t']-first[c])/86400 if first[c] is not None else None
                if days is not None and days<0:
                    raise ValueError(('age',key))
                current[c],labels=classify(days,x['turnover'],vol,x['btc'],veto)
                records[key]=(labels,veto)
            for (k,bp),book in books.items():
                if not current and not book.open:
                    continue
                batch={c:not flags[k] for c,flags in current.items() if k=='size' or not flags[k]}
                book.step(start,i,b,r,batch)
                for c in batch:
                    if c in book.open and book.open[c][0]==i:
                        x=orders[i][c]
                        amount=book.open[c][1]
                        halves[k,bp]+=not batch[c]
                        net=paired(b[c],r[c],i,amount,'pause',book.fee)[1]
                        pnl[k,bp][c,x['t']]=(c,x['week'],net)
        if any(book.open for book in books.values()):
            raise ValueError('open month end')
    weekly=[]
    with (ROOT/'m1475/weekly.csv').open() as f:
        for x in csv.DictReader(f):
            if x['basket']!=basket:
                continue
            w=x['week']
            vals={k+str(bp):round(a.weeks.get(w,0),6) for (k,bp),a in books.items()}
            for key in ('pause7','pause14','oi7','oi14'):
                if abs(float(x[key])-vals[key])>1.1e-6:
                    raise ValueError(('control',basket,w,key))
            weekly.append(dict(basket=basket,week=w,**vals))
    result=[]
    for (k,bp),book in books.items():
        v={x['week']:book.weeks.get(x['week'],0) for x in weekly}
        net=fsum(v.values())
        fills=list(pnl[k,bp].values())
        by_week=Counter()
        for c,w,p in fills:
            by_week[w]+=p
        if (len(v)!=(206 if basket in ('old','new') else 101)
            or len(fills)!=book.count['trades'] or by_week.keys()-v.keys()
            or any(abs(by_week[w]-v[w])>1e-5 for w in v)
            or abs(book.cash-4000-net)>1e-5):
            raise ValueError('accounting mismatch')
        ref=books['pause',bp]
        diff=[z-ref.weeks.get(w,0) for w,z in v.items()]
        lo,hi=intervals(diff) if bp==7 and k!='pause' else (None,None)
        result.append(dict(basket=basket,rule=k,bp=bp,trades=len(fills),net=round(net,2),
            dd_pct=round(book.dd_pct,2),**stress(fills,v),half=halves[k,bp],
            delta=round(fsum(diff),2),p05=lo,p95=hi))
    bycoin=[]
    for c in sorted({c for c,t in records}):
        for age in ('young','mature','unknown'):
            keys=[t for t in records if t[0]==c and records[t][0][0]==age]
            if not keys:
                continue
            base=pnl['pause',7]
            booked=[t for t in keys if t in base]
            vetoed=[base[t][2] for t in booked if records[t][1]]
            bycoin.append(dict(basket=basket,coin=c,age=age,signals=len(keys),trades=len(booked),
                vetoed=len(vetoed),vetoed_net=round(fsum(vetoed),2),
                best_vetoed=round(max(vetoed),2) if vetoed else None,
                **{k:round(fsum(pnl[k,7][t][2] for t in keys if t in pnl[k,7]),2) for k in RULES}))
    return result,weekly,list(groups(basket,records,pnl['pause',7])),bycoin,set(records)


def screen(results):
    table={(x['basket'],x['rule'],x['bp']):x for x in results}
    baskets=['old','new','extra','fresh']
    for k in ('oi',)+NEW:
        hit=[b for b in baskets if all(table[b,k,f]['delta']>0 for f in (7,14))
             and table[b,k,7]['dd_pct']<=table[b,'pause',7]['dd_pct']]
        robust=[b for b in baskets if table[b,k,7]['combined']>0]
        yield dict(rule=k,improved=' '.join(hit),positive_stress=' '.join(robust),
                   candidate=len(hit)>=3 and len(robust)>=3)


if __name__=='__main__':
    roots=list(map(Path,sys.argv[1:]))
    with (ROOT/'m1470/oi.csv').open() as f:
        previous=index_oi(csv.reader(f))
    with (ROOT/'m1475/fresh_oi.csv').open() as f:
        new=index_oi(csv.reader(f))
    with (Path(__file__).parent/'first.csv').open() as f:
        first={x['coin']:int(x['t']) if x['t'] else None for x in csv.DictReader(f)}
    if first.keys()!=set(COINS):
        raise ValueError('listing coverage')
    runs=[run(roots,k,previous,first) for k in ('old','new','extra')]
    if set.union(*(x[-1] for x in runs))!=previous.keys():
        raise ValueError('universe drift')
    runs.append(run(roots,'fresh',new,first))
    for j,name in enumerate(('results','weekly','groups','age_coins')):
        write(name,[row for result in runs for row in result[j]])
    write('screen',list(screen([x for r in runs for x in r[0]])))
