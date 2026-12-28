"""Fixed operating diagnostic only. No simulated substitutions in any ledger."""
from slices import root,need,filename,read,targets
import gzip,hashlib,json
from decimal import Decimal as D
from concurrent.futures import ProcessPoolExecutor
def exact(p):return json.loads((root/p).read_bytes(),parse_float=D)
def quote(book,side,q):
    need(side in (1,-1) and q>0 and max(book['bids'])<min(book['asks']),'crossed')
    levels=book['asks' if side==1 else 'bids']
    left=q
    value=D(0)
    for price in sorted(levels,reverse=side<0):
        size=min(left,levels[price])
        value+=price*size
        left-=size
        if not left:return value
    raise ValueError('depth')
def replay(job):
    symbol,t,side,lots=job
    name,end,follow,pin=read('raw165/books/index.json')[str(t)]
    need(name==filename(symbol,t) and t+1000<end<follow,'target')
    data=(root/f'raw165/books/{t}.gz').read_bytes()
    need(hashlib.sha256(data).hexdigest()==pin,'hash')
    book={'asks':{},'bids':{}}
    prev=-1
    for line in gzip.decompress(data).splitlines():
        e=json.loads(line)
        ts=int(e['ts'])
        need(e['instId']==symbol+'-USDT-SWAP' and ts>=prev,'clock')
        if ts>end:
            need(ts==follow and prev==end,'successor')
            break
        need(e['action']==('snapshot' if prev==-1 else 'update'),'snapshot')
        need(ts<=t+1000 or ts==end,'skipped timestamp')
        if prev==-1:need(ts<=t+1000,'gap at snapshot')
        prev=ts
        for k in book:
            for p,n,*_ in e[k]:
                px,qty=D(p),D(n)
                need(px>0 and qty>=0,'level')
                if qty:book[k][px]=qty
                else:book[k].pop(px,None)
    else:raise ValueError('no successor')
    value=quote(book,side,lots)
    price=value/lots
    mult,fee,limit=(10,D('.0007'),1000) if symbol=='ALGO' else (1,D('.0008'),100)
    nominal=value*mult
    return dict(t=t,book=end,price=price,nominal=nominal,fee=nominal*fee,with_fee=nominal*(1+fee),
                within_nominal=nominal<=limit,within_with_fee=nominal*(1+fee)<=limit)
