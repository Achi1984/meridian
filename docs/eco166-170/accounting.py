"""One fixed operational audit. No network, orders or trading signals."""
import csv,gzip,hashlib,json,sys
from pathlib import Path
from decimal import Decimal as D
from datetime import datetime,timezone
root=Path(__file__).resolve().parents[1]
def read(p):return json.loads((root/p).read_bytes(),parse_float=D)
def need(x,message):
    if not x:raise ValueError(message)
def sha(b):return hashlib.sha256(b).hexdigest()
fee=D('0.0007')
def size(asks):
    cash=D(1000)
    lots=0
    for px in sorted(asks):
        unit=px*10*(1+fee)
        qty=min(int(cash//unit),int(asks[px]))
        lots+=qty
        cash-=qty*unit
        if cash<unit:return lots,1000-cash
    return None,None
def consume(book,lots,buy):
    value=D(0)
    for px in sorted(book,reverse=not buy):
        used=min(lots,book[px])
        value+=px*10*used
        lots-=used
        if not lots:return value
    return None
def scan(folder,t,buy):
    name,end,nxt,pin=read(folder+'/index.json')[str(t)]
    day=datetime.fromtimestamp(t/1000,timezone.utc).date().isoformat()
    need(day.startswith('2026-12-') and name==f'ALGO-USDT-SWAP-L2orderbook-400lv-{day}.tar.gz','source')
    data=(root/f'{folder}/{t}.gz').read_bytes()
    need(sha(data)==pin and t+1000<end<nxt,'integrity')
    levels={'bids':{},'asks':{}}
    prior=0
    sizing=None
    for line in gzip.decompress(data).splitlines():
        e=json.loads(line)
        ts=int(e['ts'])
        need(e['instId']=='ALGO-USDT-SWAP' and ts>=prior,'timeline')
        if ts>end:
            need(ts==nxt and prior==end,'boundary')
            break
        need(e['action']==('update' if prior else 'snapshot') and (ts<=t+1000 or ts==end),'sequence')
        if ts>t and buy and sizing is None:
            need(prior and max(levels['bids'])<min(levels['asks']),'sizing book')
            sizing=(prior,*size(levels['asks']))
        for side,book in levels.items():
            for p,q,*_ in e[side]:
                px,v=D(p),D(q)
                need(px>0 and v>=0 and v==int(v),'level')
                if v:book[px]=int(v)
                else:book.pop(px,None)
        prior=ts
    else:raise ValueError('incomplete')
    need(max(levels['bids'])<min(levels['asks']),'crossed')
    return sizing,end,levels['asks' if buy else 'bids']
def run():
    need(sha((Path(__file__).parent/'protocol.md').read_bytes())=='6f2d678b18083cc2c8a2fb43946b884106c31df43b3c3e091ecd65c24203c7f7','protocol')
    spec=read('l235/ALGO-spec.json')['data'][0]
    need(spec['instId']=='ALGO-USDT-SWAP' and spec['lotSz']==spec['minSz']=='1' and spec['ctVal']=='10','spec')
    rates={int(x['fundingTime']):D(x['realizedRate']) for x in read('fund40/ALGO-rates.json') if x['instId']=='ALGO-USDT-SWAP'}
    marks={x['t']:D(x['row'][1]) for x in read('fund40/marks.json') if x['symbol']=='ALGO' and x['kind']=='mark' and x['row'][-1]=='1'}
    previous={}
    rows=[]
    for r in csv.DictReader((root/'ALGO165.csv').read_text().splitlines()):
        h,n,a,b=map(int,(r['minutes'],r['n'],r['entry_log'],r['exit_log']))
        need(1796083200000<=a<b<1798758000000,'period')
        x=dict(minutes=h,n=n,paper=D(r['net']),status='missing',lots=None,net=None)
        rows.append(x)
        if a>=1798416000000:continue
        s,ta,asks=scan('raw120' if h==240 else 'raw165/books',a,True)
        _,tb,bids=scan('raw125' if h==240 else 'raw165/books',b,False)
        when,q,debit=s
        x.update(sizing_ms=when,lots=q,sizing_debit=debit,entry_ms=ta,exit_ms=tb,
                 same_or_overlap=ta<=previous.get(h,0),status='depth')
        previous[h]=tb
        if not q:continue
        buy,sell=consume(asks,q,True),consume(bids,q,False)
        if buy is None or sell is None:continue
        fees=(buy+sell)*fee
        funding=sum((rates[t]*marks[t]*10*q for t in range((ta//28800000+1)*28800000,tb+1,28800000)),D(0))
        x.update(buy=buy,sell=sell,entry_debit=buy*(1+fee),fees=fees,funding=funding)
        if x['entry_debit']>1000:x.update(status='budget')
        else:x.update(status='paired',net=sell-buy-fees-funding)
    need(len(rows)==21,'coverage')
    return rows
if __name__=='__main__':print(json.dumps(run(),default=str,indent=2))
