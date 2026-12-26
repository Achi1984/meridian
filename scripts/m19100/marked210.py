"""Secondary diagnostic. Common 15m open snapshots, including unrealized PnL."""
import csv,math,sys
from pathlib import Path
from collections import defaultdict
import panel205
from study205 import WINDOWS
from weeks import weekly,top5
from portfolio120 import write
from history import guard

def path(trades,opens,fee):
    rows=iter(trades)
    item=next(rows,None)
    pnl=0.
    result={}
    for t,x in sorted(opens.items()):
        guard(t)
        if item and t>item[1]:
            raise ValueError('missing sale')
        if item and t==item[1]:
            pnl+=item[3]
            item=next(rows,None)
        live=bool(item and item[0]<=t<item[1])
        unreal=item[2]*(x/opens[item[0]]-1-fee) if live else 0.
        result[t]=(pnl+unreal,int(live))
    if item:
        raise ValueError('open')
    return result

def combined(paths):
    grid=sorted(paths[0])
    if not grid or any(p.keys()!=paths[0].keys() for p in paths):
        raise ValueError('alignment')
    prev=0.
    peak=1000.
    dd=0.
    changes=[]
    counts=defaultdict(int)
    for t in grid:
        value=math.fsum(p[t][0] for p in paths)/len(paths)
        counts[sum(p[t][1] for p in paths)]+=1
        peak=max(peak,1000+value)
        dd=max(dd,1-(1000+value)/peak)
        changes.append((t,value-prev))
        prev=value
    w=weekly(changes)
    return dict(net=prev,marked_dd=100*dd,ex5_mark=math.fsum(v for k,v in w.items() if k not in top5(w)),
        snapshots=len(grid),max_active=max(counts),majority_pct=100*sum(n for k,n in counts.items() if k>len(paths)/2)/len(grid))

def run(root):
    prices={}
    books=defaultdict(list)
    for s in panel205.SYMBOLS:
        prices[s]=panel205.build(root,s)[1]
        with Path(__file__).with_name(f'trades_{s}205.csv').open() as f:
            for r in csv.DictReader(f):
                books[s,r['period'],int(r['bp'])].append((int(r['entry']),int(r['exit']),float(r['notional']),float(r['pnl'])))
    for p,start,end in WINDOWS:
        if p not in ('2022-23','2024-26'):
            continue
        for bp in (7,14):
            paths=[path(books[s,p,bp],{t:x for t,x in prices[s].items() if start<=t<end},bp/10000) for s in panel205.SYMBOLS]
            for s,track in zip(panel205.SYMBOLS,paths):
                yield dict(period=p,bp=bp,symbol=s,**combined([track]))
            yield dict(period=p,bp=bp,symbol='equal6',**combined(paths))

if __name__=='__main__':
    write('marked210.csv',list(run(Path(sys.argv[1]))))
