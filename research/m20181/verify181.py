"""Recompute the cost test, volatility, fills and stress from individual observations."""
from collections import defaultdict
import csv,math,sys
from pathlib import Path

import risk51,engine,copilot191,maker191


def read(path):
    with path.open() as f:
        yield from csv.DictReader(f)


def check(a,b):
    if not math.isclose(float(a),float(b),abs_tol=1e-6,rel_tol=0):
        raise ValueError((a,b))


def verify(root,out):
    import claude186
    allowed=defaultdict(set)
    keys=set()
    for x in read(out/'detail.csv'):
        era,bp,t,s=x['era'],int(x['bp']),int(x['entry']),x['symbol']
        p,_=risk51.market(root,era,s)
        a=t-900000
        prices=[p.get(u) for u in range(a-20*86400000,a+1,86400000)]
        take=claude186.allow(prices,bp)
        if take!=(x['keep']=='True'):
            raise ValueError('hurdle')
        if take:
            allowed[era,bp].add((s,t))
        keys.add((era,bp,s,t))
        if x['season']=='True':
            for field,start in [('pre',a-86400000),('post',t)]:
                logs=[math.log(p[v]) for v in range(start,start+86400001,900000)]
                check(100*math.hypot(*(j-i for i,j in zip(logs,logs[1:]))),x[field])
            prices=[p[u] for u in range(t+900000,t+86400001,900000)]
            for k,fn in [('high',max),('low',min)]:
                check(100*(fn(prices)-p[t])/p[t],x[k])
    if len(keys)!=644:
        raise ValueError('incomplete')
    for x in read(out/'final196.csv'):
        if x['model']!='hurdle':
            continue
        era,bp=x['era'],int(x['bp'])
        weeks,entries=defaultdict(float),defaultdict(float)
        active=set()
        for row in read(out/f'hurdle_{era}_{bp}.csv'):
            k=row['symbol'],int(row['entry'])
            if row['sleeve']=='long':
                active.add(k)
            weeks[engine.day(int(row['exit'])).strftime('%G-%V')]+=float(row['pnl'])
            entries[k]+=float(row['pnl'])
        if active!=allowed[era,bp]:
            raise ValueError('book')
        for field,g in [('without5weeks',weeks),('without5entries',entries)]:
            check(sum(g.values()),x['net'])
            check(sum(min(v,0) if i<5 else v for i,v in enumerate(sorted(g.values(),reverse=True))),x[field])
    groups=defaultdict(list)
    for x in read(out/'fills.csv'):
        groups[x['year'],x['bp'],x['discount']].append(float(x['net']))
    saved={(r['year'],r['bp'],r['discount'],int(r['fills'])):r for r in read(out/'bounds194.csv')}
    tested=0
    for x in read(out/'maker191.csv'):
        v=groups[x['year'],x['bp'],x['discount']]
        check(len(v),x['cross'])
        check(sum(v),x['full'])
        check(sum(v)/2,x['half_expected'])
        for k in range(len(v)+1):
            record=saved[x['year'],x['bp'],x['discount'],k]
            for field,a,b in zip(('worst','expected','best'),maker191.bounds(v,k),copilot191.bounds(v,k),strict=True):
                check(a,b)
                check(a,record[field])
            tested+=1
    if len(groups)!=12 or tested!=168:
        raise ValueError('maker coverage')
    print(len(keys),'decisions and',tested,'fill scenarios checked')


if __name__=='__main__':
    verify(*map(Path,sys.argv[1:]))
