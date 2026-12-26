"""M19.208/209. Read published ledgers, hold every position size fixed."""
import csv
import math
from collections import defaultdict
from pathlib import Path
from history import guard
from panel205 import SYMBOLS
from study205 import WINDOWS
from weeks import summarize,weekly,top5
from portfolio120 import write

ERAS={p:(a,b) for p,a,b in WINDOWS if p in ('2022-23','2024-26')}


def read(root):
    books=defaultdict(list)
    for symbol in SYMBOLS:
        with (root/f'trades_{symbol}205.csv').open() as f:
            for r in csv.DictReader(f):
                p,bp=r['period'],int(r['bp'])
                start,stop=ERAS[p]
                a,b,z=int(r['entry']),int(r['exit']),float(r['pnl'])
                guard(max(a,b))
                if (r['symbol']!=symbol or bp not in (7,14) or not start<=a<b<stop or
                        not math.isfinite(z) or not r['atr']==r['pause']=='True'):
                    raise ValueError('trade')
                rows=books[symbol,p,bp]
                if rows and a<rows[-1][1]:
                    raise ValueError('overlap')
                rows.append((a,b,z))
    expected={(s,p,bp) for s in SYMBOLS for p in ERAS for bp in (7,14)}
    if set(books)!=expected:
        raise ValueError('incomplete panel')
    with (root/'spot205.csv').open() as f:
        for r in csv.DictReader(f):
            if r['period'] not in ERAS or not r['atr']==r['pause']=='True':
                continue
            key=r['symbol'],r['period'],int(r['bp'])
            expected.remove(key)
            rows=books[key]
            s=summarize([(b,z) for a,b,z in rows],())
            # Published trades and controls are each rounded to six decimals.
            tol=(len(rows)+1)*.0000005
            if (s['n']!=int(r['n']) or s['weeks']!=int(r['weeks']) or
                    abs(s['total']-float(r['net']))>tol or abs(s['own']-float(r['ex5']))>tol or
                    abs(s['dd_pct']-float(r['closed_dd']))>2*tol/10+0.0000005):
                raise ValueError(('spot205 mismatch',key))
    if expected:
        raise ValueError('missing references')
    return books


def grouped(rows,i):
    return weekly([(r[i],r[2]) for r in rows])


def shared(panel,i):
    groups={s:grouped(rows,i) for s,rows in panel.items()}
    keys=set().union(*groups.values())
    values={w:math.fsum(g.get(w,0.) for g in groups.values())/len(groups) for w in keys}
    return [(w,sum(w in g for g in groups.values()),sum(g.get(w,0.)>0 for g in groups.values()))
            for w in top5(values)]


def metrics(rows,clusters):
    s=summarize([(b,z) for a,b,z in rows],())
    ordered=sorted((z for a,b,z in rows),reverse=True)
    out=dict(n=len(rows),net=s['total'],closed_dd=s['dd_pct'],
             ex1_trade=math.fsum(ordered[1:]),ex5_trades=math.fsum(ordered[5:]))
    for i,name in enumerate(('entry','exit')):
        g=grouped(rows,i)
        own=set(top5(g))
        sync={w for w,_,_ in clusters[i]}
        if len(g)<=5 or len(sync)!=5:
            raise ValueError('insufficient weeks')
        out['ex5_'+name]=math.fsum(v for w,v in g.items() if w not in own)
        out['ex5_shared_'+name]=math.fsum(v for w,v in g.items() if w not in sync)
        out['overlap_'+name]=len(own&sync)
        out['shared_'+name]=' '.join('%04d-W%02d'%w for w,a,p in clusters[i])
        out['active_'+name]=' '.join(str(a) for w,a,p in clusters[i])
        out['positive_'+name]=' '.join(str(p) for w,a,p in clusters[i])
    return out


def run(root=Path('.')):
    guard()
    root=Path(root)
    books=read(root)
    results=[]
    for p in ERAS:
        for bp in (7,14):
            panel={s:books[s,p,bp] for s in SYMBOLS}
            clusters=[shared(panel,i) for i in (0,1)]
            equal=[(a,b,z/len(panel)) for rows in panel.values() for a,b,z in rows]
            for s,rows in {**panel,'equal6':equal}.items():
                results.append(dict(period=p,bp=bp,symbol=s,**metrics(rows,clusters)))
    write(root/'clusters210.csv',results)
    return results


if __name__=='__main__':
    run()
