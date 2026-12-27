"""M20.131–135, event order and lot arithmetic from #2949, with separate settlement of partial exits."""
from collections import defaultdict
from decimal import Decimal
import math
import engine
from engine import A,B,day


def book(case,defensive,weights,allowed,earlier,fraction):
    era,bp,algo,long,changes=case
    if fraction not in (0,.5,1) or bp not in (7,14):
        raise ValueError('invalid case')
    limit=defensive
    fee=bp/10000
    cash={A:500.,B:500.}
    held={}
    opens=defaultdict(list)
    closes=defaultdict(list)
    result=[]
    for leg,stream in [('algo',algo),('long',long)]:
        for t,end,p7,p14,value in stream:
            if not engine.PERIODS[era][0]<=day(t)<=day(end)<=engine.PERIODS[era][1] or t>=end:
                raise ValueError('calendar')
            ret=p7 if bp==7 else p14
            if leg=='long':
                if limit and not allowed[t,value]:
                    continue
                if fraction:
                    first,_=earlier[t,value]
                    if not t<first<=end:
                        raise ValueError('invalid sale')
                    opens[first]
                    if first==end:
                        ret=earlier[t,value][1]
            opens[t].append((leg,value,end,ret))
            opens[end]
            if leg=='algo' and str(t) in changes:
                opens[changes[str(t)][0]]
    for t in sorted(opens):
        for key,entry,symbol,size,ret,final in sorted(closes[t]):
            book_id,leg=key
            pnl=size*ret
            cash[book_id]+=pnl
            if final:
                del held[key]
            else:
                held[key]-=size*(1+fee)
            result.append(dict(era=era,bp=bp,base=book_id,entry=entry,exit=t,
                               sleeve=leg,symbol=symbol,size=size,pnl=pnl))
        for leg,value,end,ret in sorted(opens[t]):
            is_algo=leg=='algo'
            symbol='ALGO' if is_algo else value
            w=weights[t] if defensive else 1.
            requests={}
            for account in ((A,B) if is_algo else (B,)):
                if (account,leg) in held:
                    raise ValueError('same-leg overlap')
                cap=min(cash[account],500.)
                if cap<=0:
                    raise ValueError('insolvent')
                used=math.fsum(n for (k,_),n in held.items() if k==account)
                budget=max(0.,min(cap*w*(1 if account==A else .5),cap-used))/(1+fee)
                requests[account]=math.floor(budget/value/10) if is_algo else budget
            if is_algo and limit:
                lots=int(Decimal(500)//(Decimal(str(value))*10))
                requests[A],requests[B]=engine.allocate(requests[A],requests[B],lots)
            for account,n in requests.items():
                size=n*10*value if is_algo else n
                if size<=1e-9:
                    continue
                key=account,leg
                held[key]=size*(1+fee)
                if math.fsum(x for (k,_),x in held.items() if k==account)>min(cash[account],500.)+1e-7:
                    raise ValueError('capital exceeded')
                if not is_algo and fraction:
                    first,part=earlier[t,value]
                    if first<end:
                        sold=size*fraction
                        closes[first].append((key,t,symbol,sold,part,fraction==1))
                        size-=sold
                if is_algo and str(t) in changes:
                    early,part,frac=changes[str(t)]
                    if not t<early<end or frac not in (.5,1.):
                        raise ValueError('split')
                    sold=n//2*10*value if frac==.5 else size
                    if sold:
                        closes[early].append((key,t,symbol,sold,part,sold==size))
                        size-=sold
                if size:
                    closes[end].append((key,t,symbol,size,ret,True))
    if held or abs(sum(cash.values())-1000-math.fsum(r['pnl'] for r in result))>1e-7:
        raise ValueError('settlement')
    return result
