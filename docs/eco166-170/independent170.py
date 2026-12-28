"""ECO167 second calculation from immutable ALGO snapshots, independently replayed."""
import json, csv, gzip, hashlib
from pathlib import Path
from decimal import Decimal as D
from itertools import groupby

ROOT=Path(__file__).resolve().parents[1]
FEE=D("0.0007")
BUDGET=D(1000)
SYMBOL="ALGO-USDT-SWAP"

def read(p):
    return json.loads((ROOT/p).read_bytes(),parse_float=D)

def validate(ok, detail):
    if not ok:
        raise ValueError(detail)

def book(directory,clock,side):
    index=read(directory+'/index.json')
    if str(clock) not in index:
        validate(1798416000000<=clock<1798502400000,clock)
        return None
    name,expected,next_event,h=index[str(clock)]
    data=(ROOT/directory/(str(clock)+'.gz')).read_bytes()
    validate(name.startswith(SYMBOL+'-') and hashlib.sha256(data).hexdigest()==h,name)
    levels={}
    base=None
    last=-1
    stream=(json.loads(line) for line in gzip.decompress(data).splitlines())
    for ts,group in groupby(stream, key=lambda msg:int(msg['ts'])):
        validate(last<ts<1798758000000,ts)
        if last>clock+1000:
            validate(last==expected and ts==next_event and base is not None,clock)
            return base,last,sorted(levels.items(),reverse=side=='bids')
        for msg in group:
            validate(msg['instId']==SYMBOL and msg['action']==('snapshot' if last==-1 else 'update'),ts)
            for level in msg[side]:
                price,size=map(D,level[:2])
                validate(price>0 and size>=0 and int(size)==size, level)
                if size:
                    levels[price]=int(size)
                else:
                    levels.pop(price,None)
            last=ts
        if ts<=clock:
            base=ts,levels.copy()
    raise ValueError('incomplete L2 segment')

def size(asks):
    cash=BUDGET
    lots=0
    for px,available in asks:
        debit=px*10*(1+FEE)
        qty=min(int(cash//debit),available)
        lots+=qty
        cash-=qty*debit
        if qty<available or cash<debit:
            return lots
    return None

def sweep(levels,lots):
    cost=D(0)
    for px,n in levels:
        matched=min(n,lots)
        cost+=matched*10*px
        lots-=matched
        if lots==0:
            return cost
    return None

def run():
    marks={q['t']:D(q['row'][1]) for q in read('fund40/marks.json') if q['kind']=='mark' and q['symbol']=='ALGO' and q['row'][-1]=='1'}
    rates={int(q['fundingTime']):D(q['realizedRate']) for q in read('fund40/ALGO-rates.json') if q['instId']==SYMBOL}
    trades=[]
    latest={}
    for row in csv.DictReader((ROOT/'ALGO165.csv').read_text().splitlines()):
        h,n=int(row['minutes']),int(row['n'])
        start,end=int(row['entry_log']),int(row['exit_log'])
        validate(0<start<end<1798758000000,n)
        trade=dict(minutes=h,n=n,lots=None,status='missing',net=None,paper=D(row['net']),buy=None,sell=None,fees=None,funding=None,entry_ms=None,exit_ms=None,sizing_ms=None,overlap=None)
        trades.append(trade)
        entry=book('raw120' if h==240 else 'raw165/books',start,'asks')
        exitbook=book('raw125' if h==240 else 'raw165/books',end,'bids')
        if not entry or not exitbook:
            continue
        (when,asks),a,offers=entry
        _,b,bids=exitbook
        validate(when<=start<a<b,n)
        lots=size(sorted(asks.items()))
        trade.update(entry_ms=a,exit_ms=b,sizing_ms=when,lots=lots,overlap=latest.get(h,-1)>a,status='depth')
        latest[h]=b
        if not lots:continue
        buy=sweep(offers,lots)
        sell=sweep(bids,lots)
        trade.update(buy=buy,sell=sell)
        if buy is None or sell is None:continue
        fees=(sell+buy)*FEE
        funding=sum((rates[t]*marks[t]*10*lots for t in range((a//28800000+1)*28800000,b+1,28800000)),D(0))
        trade.update(fees=fees,funding=funding)
        if buy*(1+FEE)>BUDGET:
            trade.update(status='budget')
        else:
            trade.update(status='paired',net=sell-buy-fees-funding)
    validate(len(trades)==21 and len({(r['minutes'],r['n']) for r in trades})==21,'coverage')
    summary={}
    for h in [60,120,240,480]:
        group=[r for r in trades if r['minutes']==h and r['status']=='paired']
        summary[str(h)]={'paired':len(group),'paper':sum(r['paper'] for r in group),'l2':sum(r['net'] for r in group)}
    return dict(trades=trades,summary=summary)

if __name__=='__main__':
    print(json.dumps(run(),default=str,indent=2))
