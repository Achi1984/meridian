"""Fixed ALGO holding windows. Historical counterfactuals, 100 USDT per signal."""
from collections import defaultdict
import csv
from hashlib import sha256
import json
from math import fsum,isclose,isfinite
from pathlib import Path
import sys

Q=900000
STOP=1796083200000
FIVE=300000
PIN='c44b53ba9814415c28fa61817cbea67dbcfde9ff8eaa2d1e3424a4181eb6ac6a'
KEYS='era bp entry exit base delay short failed tired'.split()


def flags(bars,entry):
    if entry%Q!=FIVE or entry>=STOP:
        raise ValueError('ALGO entry')
    end=entry-FIVE
    seq=[bars.get(t) for t in range(end-97*Q,end,Q)]
    def valid(window):
        return all(x and x['volume']>0 and 0<x['close']<=x['high']<float('inf') for x in window)
    failed=tired=None
    if valid(seq[-21:]):
        high=max(x['high'] for x in seq[-21:-1])
        failed=int(seq[-1]['high']>high>=seq[-1]['close'])
    if valid(seq):
        tired=int(seq[-97]['close']<seq[-1]['close']<=seq[-5]['close'])
    return failed,tired


def outcome(prices,rates,a,b,bp,side):
    if not 0<a<b<STOP or bp not in (7,14) or side not in (-1,1):
        raise ValueError('contract')
    if not all(t in rates for t in range((a//(32*Q)+1)*32*Q,b+1,32*Q)):
        raise ValueError('missing funding')
    events=[t for t in rates if a<t<=b]
    if not all(0<prices.get(t,0)<float('inf') for t in [a,b,*events]):
        raise ValueError('missing price')
    q=100/prices[a]
    gross=side*q*(prices[b]-prices[a])
    funding=-side*q*fsum(prices[t]*rates[t] for t in events)
    fees=q*(prices[a]+prices[b])*bp/10000
    if not isfinite(gross+funding-fees):
        raise ValueError('invalid result')
    return gross,funding,fees,gross+funding-fees


def replay(root,source):
    from engine import inputs
    feed=json.loads((root/'m194/ALGO_bars.json').read_bytes())
    bars={x['time']:x for x in feed['bars'] if x['time']<STOP}
    rates={int(t):float(f) for t,f in feed['rates'].items() if int(t)<STOP}
    archive=sha256(json.dumps([bars,rates],separators=(',',':'),sort_keys=True).encode())
    rows=[]
    for era,bp,events,_,_ in inputs(source):
        for a,b,r7,r14,p in events:
            if not 0<a<a+Q<b<STOP:
                raise ValueError('scope')
            failed,tired=flags(bars,a)
            path=json.loads((root/'m195/paths'/f'{a-FIVE}.json').read_bytes())
            prices={x['time']:x['open'] for x in path if a<=x['time']<=b and x['volume']>0}
            archive.update(json.dumps(prices,sort_keys=True).encode())
            gross,funding,fee,base=outcome(prices,rates,a,b,bp,1)
            if p!=prices[a] or not isclose(base,100*(r7 if bp==7 else r14),rel_tol=0,abs_tol=1e-8):
                raise ValueError('baseline mismatch')
            delay=outcome(prices,rates,a+Q,b,bp,1)[-1]
            short=outcome(prices,rates,a,b,bp,-1)[-1]
            rows.append(dict(era=era,bp=bp,entry=a,exit=b,base=base,delay=delay,short=short,
                             failed=failed,tired=tired,gross=gross,funding=funding,fees=fee))
    if archive.hexdigest()!=PIN:
        raise ValueError(archive.hexdigest())
    if len(rows)!=232 or len({(r['entry'],r['bp']) for r in rows})!=232:
        raise ValueError('ALGO coverage')
    return rows


def summary(rows):
    groups=defaultdict(list)
    for r in rows:
        result='win' if r['base']>0 else ('loss' if r['base']<0 else 'flat')
        for tag in ('all',result,*(f'{k}_{r[k]}' if r[k] is not None else f'{k}_unknown' for k in ('failed','tired'))):
            groups[r['era'],r['bp'],tag].append(r)
    for (era,bp,tag),g in sorted(groups.items()):
        yield dict(era=era,bp=bp,group=tag,n=len(g),wins=sum(x['base']>0 for x in g),
                   **{k:round(fsum(x[k] for x in g),9) for k in ('gross','funding','fees','base','delay','short')})


if __name__=='__main__':
    rows=replay(*map(Path,sys.argv[1:3]))
    if len(sys.argv)>3:
        with Path(sys.argv[3]).open('w',newline='') as f:
            writer=csv.DictWriter(f,KEYS,extrasaction='ignore',lineterminator='\n')
            writer.writeheader()
            writer.writerows(rows)
    table=list(summary(rows))
    writer=csv.DictWriter(sys.stdout,list(table[0]),lineterminator='\n')
    writer.writeheader()
    writer.writerows(table)
