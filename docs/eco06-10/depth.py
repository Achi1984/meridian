"""ECO06–08. Synthetic, integer lots and ticks only, never submits anything."""
from dataclasses import dataclass
from fractions import Fraction as F
import oracle

DAY=946684800000
LIMIT_MS=500  # dummy fixture, not an operating rule

@dataclass(frozen=True)
class Clock:
    event:int
    published:int
    received:int
    stored:int
    decision:int
    arrival:int

@dataclass(frozen=True)
class Book:
    symbol:str
    seq:int
    exchange:int
    received:int
    bids:tuple
    asks:tuple

def check(ok,why):
    if not ok: raise ValueError(why)

def timeline(*values):
    check(all(type(t) is int and DAY<=t<DAY+86400000 for t in values)
          and tuple(sorted(values))==values,'unknown, out of order or outside dummy day')

def evaluate(symbol,side,qty,bp,clock,book,expected_seq):
    timeline(clock.event,clock.published,clock.received,clock.stored,clock.decision,clock.arrival)
    check(symbol in ('TEST_ALGO','TEST_WLD') and symbol==book.symbol,'wrong instrument')
    check(type(book.seq) is type(expected_seq) is int and book.seq==expected_seq>0,'unproven sequence')
    timeline(book.exchange,book.received,clock.decision)
    check(clock.arrival-book.exchange<=LIMIT_MS,'stale by arrival')
    check(side in ('buy','sell') and type(qty) is int and qty>0,'side or lots')
    check(type(bp) is int and 0<=bp<=10000,'fee')
    for levels,direction in ((book.bids,-1),(book.asks,1)):
        check(type(levels) is tuple and levels,'missing book')
        prev=None
        for row in levels:
            check(type(row) is tuple and len(row)==2 and all(type(v) is int and v>0 for v in row),'level')
            check(prev is None or (row[0]-prev)*direction>0,'unsorted levels')
            prev=row[0]
    bid,ask=book.bids[0][0],book.asks[0][0]
    check(bid<ask,'locked or crossed')
    levels=book.asks if side=='buy' else book.bids
    left=qty
    fills=[]
    for price,size in levels:
        take=min(left,size)
        fills.append((price,take))
        left-=take
        if not left:break
    value=sum(p*q for p,q in fills)
    fee=F(value*bp,10000)
    check((qty-left,value,fee)==oracle.execute(side,qty,levels,bp),'oracle mismatch')
    avg=F(value,qty-left)
    mid=F(bid+ask,2)
    spread=F(ask-bid,2)*(qty-left)
    impact=(avg-ask if side=='buy' else bid-avg)*(qty-left)
    return dict(state='LOCKED',symbol=symbol,side=side,qty=qty,filled=qty-left,missing=left,
                fills=tuple(fills),value=value,fee=fee,mid=mid,spread=spread,impact=impact,
                partial_vwap=avg,full_vwap=avg if left==0 else None,decision=clock.decision,
                arrival=clock.arrival,seq=book.seq,bbo=(bid,ask))

def paired(a,b,funding_flow,model_net):
    check(a['symbol']==b['symbol'] and a['side']!=b['side'] and a['qty']==b['qty']
          and a['seq']<b['seq'] and a['arrival']<b['decision'],'incompatible legs')
    if a['missing'] or b['missing'] or funding_flow is None or model_net is None:
        return dict(state='LOCKED',net=None,delta=None)
    check(all(type(v) in (F,int) for v in (funding_flow,model_net)),'exact units')
    sign=1 if a['side']=='buy' else -1
    gross=sign*(b['value']-a['value'])
    spread=a['spread']+b['spread']
    impact=a['impact']+b['impact']
    fees=a['fee']+b['fee']
    check(gross==sign*(b['mid']-a['mid'])*a['qty']-spread-impact,'attribution')
    net=gross-fees+funding_flow
    return dict(state='LOCKED',net=net,delta=net-model_net,fees=fees,spread=spread,impact=impact)

def example(start=DAY,side='buy',quantity=4,seq=10,offset=0):
    c=Clock(*(start+t for t in (0,10,20,30,50,100)))
    b=Book('TEST_ALGO',seq,start+25,start+35,((99+offset,2),(98+offset,3)),
           ((101+offset,1),(102+offset,4)))
    return evaluate(b.symbol,side,quantity,7,c,b,seq)
