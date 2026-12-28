"""ECO196–198 independent reverse L2 inspection. Amounts in USDT. No orders."""
import json,gzip,csv
from pathlib import Path
from decimal import Decimal as D
from bisect import bisect_right,bisect_left
from itertools import accumulate
ROOT=Path(__file__).resolve().parents[1]
def check(cond):
    if not cond: raise ValueError('inconsistent ALGO L2 records')
def levels(events,k):
    latest={}
    for e in reversed(events):
        for price,size,*_ in reversed(e[k]):
            latest.setdefault(price,size)
    ladder=[]
    for price,size in latest.items():
        p=D(price)*100000
        q=D(size)
        check(p>0 and q>=0 and int(p)==p and int(q)==q)
        if q:ladder.append((int(p),int(q)))
    check(ladder and len({p for p,q in ladder})==len(ladder))
    return sorted(ladder,reverse=k=='bids')
def consume(ladder,qty):
    n=0
    for i,(p,q) in enumerate(ladder,1):
        n+=min(q,qty)*p
        if q>=qty:return i,n
        qty-=q
    raise ValueError('insufficient depth')
def inspect(path,key):
    with gzip.open(path) as f: stream=[json.loads(line) for line in f]
    times=[int(e['ts']) for e in stream]
    check(times==sorted(times) and 1796083200000<=times[0]<=key+1000<times[-1]<1798758000000)
    check(all(e['instId']=='ALGO-USDT-SWAP' and e['action']==('update' if i else 'snapshot') for i,e in enumerate(stream)))
    ts=times[bisect_right(times,key+1000)]
    stop=bisect_right(times,ts)
    check(stop<len(times))
    asks,bids=[levels(stream[:stop],s) for s in ('asks','bids')]
    check(asks[0][0]>bids[0][0])
    # Each price tick per 10-ALGO lot represents 0.0001 USDT.
    amounts=list(accumulate(p*q for p,q in asks))
    target=1000*10000
    cross=bisect_left(amounts,target)+1
    check(cross<=len(asks))
    cap=target*10000//10007
    i=bisect_right(amounts,cap)
    lots=sum(q for p,q in asks[:i])+(cap-(amounts[i-1] if i else 0))//asks[i][0]
    check(lots>0)
    a,buy=consume(asks,lots)
    b,sell=consume(bids,lots)
    check(buy<=cap<consume(asks,lots+1)[1])
    return dict(book_ms=ts,lots=lots,ask_levels=a,bid_levels=b,ask_levels_1000=cross,
        ask=D(asks[0][0])/100000,bid=D(bids[0][0])/100000,
        buy=D(buy)/10000,sell=D(sell)/10000,buy_fee=D(7*buy)/10**8,sell_fee=D(7*sell)/10**8)
def run():
    data=[]
    with (ROOT/'ALGO190.csv').open() as f:
        for x in csv.DictReader(f):
            t=int(x['t'])
            key=int(x['inputs_by_ms'])
            check(1796083200000<=t<key<1798758000000 and not x['actual_received_ms'])
            path=ROOT/'raw195'/f'{key}.gz'
            item=dict(h=int(x['h']),t=t,inputs_by_ms=key)
            if path.exists():item.update(inspect(path,key))
            else:
                check(t==1798449300000)
                item.update(book_ms=None)
            data.append(item)
    check(len(data)==len(set(x['inputs_by_ms'] for x in data))==11)
    check({int(p.stem) for p in (ROOT/'raw195').glob('*.gz')}=={x['inputs_by_ms'] for x in data if x['book_ms']})
    return data
if __name__=='__main__':print(json.dumps(run(),default=str,indent=2))
