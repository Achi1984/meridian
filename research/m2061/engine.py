"""M20.61–75. Offline replay of frozen M19 signals. All notionals in USDT."""
from collections import defaultdict, Counter
from decimal import Decimal
import csv, hashlib, json, math, sys
from pathlib import Path
from replay46 import PERIODS, day, save

DIGEST = '3acb6fcfe2ff35ab06e82376d63290bd5638a34e2fdf61b27f97d83160cb9115'
MODELS = ('fixed','limit','cash','full','corr')
A, B = 'algo_half','183_half'


def allocate(a,b,limit):
    if any(type(x) is not int or x<0 for x in (a,b,limit)):
        raise ValueError('lots')
    if a+b<=limit:
        return a,b
    # Round first quota to nearest integer, half up (Hamilton, two sleeves).
    first=(2*a*limit+a+b)//(2*(a+b))
    return first,limit-first


def inputs(path):
    raw=Path(path).read_bytes()
    if hashlib.sha256(raw).hexdigest()!=DIGEST:
        raise ValueError('unrecognized M19 archive')
    return json.loads(raw)


def correlated(rho):
    if rho is None:
        return True
    if not math.isfinite(rho) or abs(rho)>1:
        raise ValueError('correlation')
    return rho>=.8


def simulate(era,bp,algo,long,changes,mode,lookup=None):
    if mode not in MODELS or bp not in (7,14) or era not in PERIODS:
        raise ValueError('scenario')
    fee=bp/10000
    events=defaultdict(list)
    exits=defaultdict(list)
    counters=Counter()
    for leg,rows in [('algo',algo),('long',long)]:
        for r in rows:
            t,end=r[:2]
            if not PERIODS[era][0]<=day(t)<=day(end)<=PERIODS[era][1] or t>=end:
                raise ValueError('calendar')
            events[t].append((leg,r))
            events[end]
            if leg=='algo' and str(t) in changes:
                early,ret,f=changes[str(t)]
                if not t<early<end or f not in (.5,1.):
                    raise ValueError('split')
                events[early]
    held={}
    cash={A:500.,B:500.}
    journal=[]
    for t in sorted(events):
        for key,qty,pnl,last,entry in sorted(exits[t]):
            book,leg=key
            symbol,remaining=held[key]
            cash[book]+=pnl
            if last:
                del held[key]
            else:
                held[key]=symbol,remaining-qty
            journal.append(dict(era=era,bp=bp,base=book,entry=entry,exit=t,
                                sleeve=leg,symbol=symbol,size=qty,pnl=pnl))
        for leg,row in sorted(events[t]):
            symbol='ALGO' if leg=='algo' else row[4]
            is_algo=leg=='algo'
            if not is_algo and symbol=='ALGO':
                raise ValueError('unexpected ALGO long')
            books=([A] if mode in ('cash','full') else [A,B]) if is_algo else [B]
            wanted={A:0,B:0}
            for book in books:
                if (book,leg) in held:
                    continue
                cap=min(500.,cash[book])
                if cap<=0:
                    raise ValueError('insolvent')
                used=math.fsum(x*(1+fee) for (b,_),(_,x) in held.items() if b==book)
                share=1 if book==A or mode=='full' else .5
                budget=max(0.,min(cap*share,cap-used))/(1+fee)
                wanted[book]=math.floor(budget/row[4]/10) if is_algo else budget
            if not sum(wanted.values()):
                continue
            used_algo=sum(n for s,n in held.values() if s=='ALGO')
            free=500.-used_algo if is_algo and mode!='fixed' else math.inf
            others={s for s,_ in held.values() if s!=symbol}
            if mode=='corr' and others:
                other=next(iter(others)) if is_algo else symbol
                rho=lookup(other,t)
                counters['pairs']+=1
                counters['unknown']+=int(rho is None)
                if correlated(rho):
                    counters['bound']+=1
                    free=max(0.,500.-sum(n for _,n in held.values()))
            if is_algo and math.isfinite(free):
                limit=int(Decimal(str(max(0.,free)))//(Decimal(str(row[4]))*10))
                a,b=allocate(wanted[A],wanted[B],limit)
                counters['cuts']+=int(a+b<sum(wanted.values()))
                wanted[A],wanted[B]=a,b
            if not is_algo:
                counters['long_cuts']+=int(wanted[B]>free)
                wanted[B]=min(wanted[B],free)
            for book in books:
                lots=wanted[book]
                size=lots*10*row[4] if is_algo else lots
                if size<=1e-9:
                    continue
                key=book,leg
                held[key]=symbol,size
                if sum(x*(1+fee) for (b,_),(_,x) in held.items() if b==book)>min(cash[book],500)+1e-7:
                    raise ValueError('capital exceeded')
                if is_algo and str(t) in changes:
                    early,ret,f=changes[str(t)]
                    sold=lots//2*10*row[4] if f==.5 else size
                    if sold:
                        exits[early].append((key,sold,sold*ret,sold==size,t))
                        size-=sold
                if size:
                    exits[row[1]].append((key,size,size*row[2 if bp==7 else 3],True,t))
            if mode!='fixed' and sum(n for s,n in held.values() if s=='ALGO')>500.0000001:
                raise ValueError('ALGO cap')
    if held or abs(sum(cash.values())-1000-math.fsum(x['pnl'] for x in journal))>1e-7:
        raise ValueError('settlement')
    return journal,counters


def generate(path,output,lookup=None):
    data=inputs(path)
    output=Path(output)
    output.mkdir(exist_ok=True)
    diagnostics=[]
    for mode in MODELS:
        if mode=='corr' and lookup is None:
            continue
        rows=[]
        for case in data:
            trades,counts=simulate(*case,mode,lookup)
            rows.extend(trades)
            diagnostics.append(dict(model=mode,era=case[0],bp=case[1],
                                    **{k:counts[k] for k in ('cuts','long_cuts','pairs','unknown','bound')}))
        save(output/(mode+'.csv'),rows)
    save(output/'coverage.csv',diagnostics)


if __name__=='__main__':
    if len(sys.argv)==4:
        import corr
        generate(sys.argv[1],sys.argv[2],corr.build(Path(sys.argv[3])))
    else:
        generate(*sys.argv[1:])
