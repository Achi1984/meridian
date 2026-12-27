"""Frozen #2930 simulation. Requires sibling research/m20 on PYTHONPATH."""
import csv, math, sys, json, hashlib
from collections import defaultdict
from datetime import datetime, date, timezone
from pathlib import Path
import regime, portfolio

PERIODS={'early':(date(2022,1,29),date(2023,12,31)), 'OKX':(date(2024,1,29),date(2026,11,30))}
FIELDS='era bp base entry exit sleeve symbol size pnl'.split()

def day(t):
    return datetime.fromtimestamp(t/1000,timezone.utc).date()

def ledger(era,bp,algo,long,changes,base,weights):
    """Two separate capital pools of 500, committed amounts remain locked until exit."""
    rotation=base=='183_half'
    share=.5 if rotation else 1.
    signals=defaultdict(list)
    exits=defaultdict(list)
    held={}
    cash=500.
    fee=bp/10000
    for leg,rows in [('algo',algo),('long',long if rotation else [])]:
        for row in rows:
            t,end=row[:2]
            if not PERIODS[era][0]<=day(t)<=day(end)<=PERIODS[era][1] or end<=t:
                raise ValueError('calendar')
            signals[t].append((leg,row))
            signals[end]
            if leg=='algo' and str(t) in changes:
                signals[changes[str(t)][0]]
    for t in sorted(signals):
        for leg,qty,pnl,last,entry in sorted(exits[t]):
            symbol,reserve=held[leg]
            cash+=pnl
            if last:
                del held[leg]
            else:
                held[leg]=(symbol,reserve-qty*(1+fee))
            yield dict(era=era,bp=bp,base=base,entry=entry,exit=t,sleeve=leg,symbol=symbol,size=qty,pnl=pnl)
        for leg,row in sorted(signals[t]):
            symbol='ALGO' if leg=='algo' else row[4]
            if leg in held or any(s==symbol for s,_ in held.values()):
                continue
            cap=min(500.,cash)
            reserved=math.fsum(r for s,r in held.values())
            weight=weights[day(t)]
            if weight not in (.25,.5,.75,1.) or cap<=0:
                raise ValueError('budget')
            size=max(0.,min(cap*share*weight,cap-reserved))/(1+fee)
            if leg=='algo':
                lots=math.floor(size/row[4]/10)
                size=lots*10*row[4]
            if size<=1e-9:
                continue
            held[leg]=(symbol,size*(1+fee))
            if reserved+held[leg][1]>cap+1e-7:
                raise ValueError('overcommitted')
            if leg=='algo' and str(t) in changes:
                early,ret,f=changes[str(t)]
                if not t<early<row[1] or f not in (.5,1.):
                    raise ValueError('sale')
                sold=lots//2*10*row[4] if f==.5 else size
                if sold:
                    exits[early].append((leg,sold,sold*ret,sold==size,t))
                    size-=sold
            if size:
                exits[row[1]].append((leg,size,size*row[2 if bp==7 else 3],True,t))
    if held:
        raise ValueError('unsettled')

def save(path,rows):
    with open(path,'w',newline='') as f:
        out=csv.DictWriter(f,fieldnames=rows[0].keys(),lineterminator='\n')
        out.writeheader()
        out.writerows(rows)

def run(inputs,prices,folder,out):
    for file,digest in ((inputs,"3acb6fcfe2ff35ab06e82376d63290bd5638a34e2fdf61b27f97d83160cb9115"),(prices,"6c202c40ac1b9ffe53fed2bcd7495941508801cccf4697f5d6d51f4a79abf6eb")):
        if hashlib.sha256(Path(file).read_bytes()).hexdigest()!=digest:
            raise ValueError("input snapshot")
    with open(prices) as f:
        btc={date.fromisoformat(d):float(c) for d,c in csv.reader(f)}
    maps={k:regime.signals(btc,*v) for k,v in PERIODS.items()}
    books={'fixed':[],'dyn':[]}
    for era,bp,a,s,ch in json.loads(Path(inputs).read_text()):
        portfolio.replay(folder,era,bp,1000)
        with open(Path(folder)/f'flows_{era}_{bp}_215.csv') as f:
            old=list(csv.DictReader(f))
        for mode,book in books.items():
            w={d:1. if mode=='fixed' else v['weight'] for d,v in maps[era].items()}
            for base in ('algo_half','183_half'):
                rows=list(ledger(era,bp,a,s,ch,base,w))
                if mode=='fixed':
                    ref=[r for r in old if r['base']==base]
                    for r,q in zip(rows,ref,strict=True):
                        if r['exit']!=int(q['exit_ms']) or abs(r['pnl']-float(q['pnl']))>5.01e-7:
                            raise ValueError('baseline mismatch')
                book.extend(rows)
    for mode,book in books.items():
        save(Path(out)/f'm20{mode}.csv',book)
    return books,maps

if __name__=='__main__':
    run(*sys.argv[1:])
