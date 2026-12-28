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
    name,end,follow,pin=read('raw120/index.json')[str(t)]
    need(name==filename(symbol,t) and t+1000<end<follow,'target')
    data=(root/f'raw120/{t}.gz').read_bytes()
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
def run():
    w=exact('raw120/wld.json')['accounts']['baseline']
    need(w['ledger']==exact('raw115/wld.json')['accounts']['baseline']['ledger'] and len(w['ledger'])==18,'WLD change')
    need(read('raw120/algo.json')['closed']==4 and not read('raw120/algo.json')['live'],'ALGO change')
    pairs=[]
    for i,(r,d) in enumerate(zip(read('receive52.json')['rows'],read('depth105.json')['rows']),1):
        need(r['inputs_by']==d['t'] and r['receipt'] is r['fill'] is None,'prior')
        pairs.append(('ALGO',i,1,d['lots'],r['inputs_by'],r['entry_print']))
    for i,x in enumerate(w['ledger'],1):
        pairs.append(('WLD',i,x['side'],int(100/x['entry_fill']),x['signal_observed_ms'],x['entry_receipt_ms']))
    jobs=[(s,t,side,q) for s,i,side,q,a,b in pairs for t in (a,b)]
    need(len(jobs)==44 and len(set(jobs))==43,'pairs')
    with ProcessPoolExecutor(max_workers=4) as pool:
        results=list(pool.map(replay,jobs))
    out=[]
    for j,(s,i,side,q,a,b) in enumerate(pairs):
        early,late=results[2*j:2*j+2]
        row=dict(symbol=s,n=i,side=side,lots=q,early=early,late=late,lag=b-a,fill=None)
        if s=='ALGO':
            need(early['with_fee']==D(read('depth105.json')['rows'][i-1]['debit']),'baseline')
        else:
            x=w['ledger'][i-1]
            stop=x['entry_fill']*(1-D('.02')*side)
            row.update(stop=stop,early_beyond=(early['price']-stop)*side<=0,late_beyond=(late['price']-stop)*side<=0)
        out.append(row)
    need(filename('WLD',w['position']['signal_observed_ms']) not in {x['file'] for x in read('old/l235/manifest.json')},'review new book')
    return out
if __name__=='__main__':print(json.dumps(run(),default=str,indent=2))
