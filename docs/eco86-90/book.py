"""Rebuild one fixed WLD observation from an archived UTC day, without orders."""
import json,tarfile,hashlib
from pathlib import Path
from decimal import Decimal as D
root=Path(__file__).resolve().parents[1]
def require(ok,why):
    if not ok: raise ValueError(why)
def load(path):return json.loads((root/path).read_bytes(),parse_float=D)
def quote():
    p=load('raw90/wld-breakout-forward.json')['accounts']['baseline']['position']
    spec=load('raw90/WLD-spec.json')['data'][0]
    require(spec['instId']=='WLD-USDT-SWAP' and spec['ctVal']==spec['lotSz']=='1','instrument')
    t=p['signal_observed_ms']
    file=root/'raw90/wld27.tar.gz'
    require(hashlib.sha256(file.read_bytes()).hexdigest()=='2f01f8c0a2f3e4f4c1926cdbb7216af5fb8b4e7d18b3016e8a10805b31523ed7','archive')
    lines=[]
    last=1798329600000
    hit=None
    with tarfile.open(file,'r|gz') as arc:
        f=arc.next()
        require(f.name=='WLD-USDT-SWAP-L2orderbook-400lv-2026-12-27.data','file')
        for line in arc.extractfile(f):
            ts=int(line.split(b'"ts":"')[1][:13])
            require(last<=ts<1798416000000,'time')
            if hit and ts>hit:break
            if b'"action":"snapshot"' in line:lines=[]
            lines.append(line)
            if ts>t+1000:hit=ts
            last=ts
        else:raise ValueError('incomplete')
    book={'asks':{},'bids':{}}
    for i,line in enumerate(lines):
        x=json.loads(line)
        require(x['instId']==spec['instId'] and x['action']==('update' if i else 'snapshot'),'message')
        for side,levels in book.items():
            for px,q,*_ in x[side]:
                px,q=D(px),D(q)
                require(px>0 and q>=0,'level')
                if q:levels[px]=q
                else:levels.pop(px,None)
    bid=max(book['bids'])
    ask=min(book['asks'])
    require(ask>bid and p['side']==-1 and hit<p['entry_receipt_ms'],'short')
    lots=int(p['quantity'])
    require(lots>0 and book['bids'][bid]>=lots,'depth')
    trades=sorted(load('raw90/tape.json')['data'],key=lambda x:int(x['tradeId']))
    require(all(int(y['tradeId'])==int(x['tradeId'])+1 and int(y['ts'])>=int(x['ts']) and x['instId']==y['instId']==spec['instId'] for x,y in zip(trades,trades[1:])),'sequence')
    receipt=p['entry_receipt_ms']
    require(int(trades[0]['ts'])<receipt<int(trades[-1]['ts']),'bracket')
    after=next(x for x in trades if int(x['ts'])>receipt)
    return dict(model=p['entryFill'],seen=t,ts=hit,bid=bid,ask=ask,size=book['bids'][bid],lots=lots,
        model_minus_book=(p['entryFill']-bid)*lots,receipt=receipt,print_ts=after['ts'],print_px=after['px'],fill=None)
if __name__=='__main__':print(quote())
