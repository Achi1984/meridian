"""Forward replay, read only. No trades or inferred receipts."""
import csv,sys,gzip,json,hashlib
from decimal import Decimal as D
from pathlib import Path
root=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(root/'end120'))
from slices import filename,need,read
def replay(key,meta):
    name,end,follow,pin=meta
    data=(root/f'raw195/{key}.gz').read_bytes()
    need(name==filename('ALGO',key) and hashlib.sha256(data).hexdigest()==pin,'source')
    book={'asks':{},'bids':{}}
    last=None
    for line in gzip.decompress(data).splitlines():
        e=json.loads(line)
        t=int(e['ts'])
        need(e['instId']=='ALGO-USDT-SWAP' and (last is None or t>=last),'order')
        if t>end:
            need(t==follow and last==end and end>key+1000,'end')
            break
        need(t<=key+1000 or (last is not None and t==end),'gap')
        need(e['action']==('snapshot' if last is None else 'update'),'action')
        for side in book:
            for a,b,*_ in e[side]:
                p,n=D(a),D(b)
                need(p.is_finite() and n.is_finite() and p>0 and n>=0,'level')
                if n:book[side][p]=n
                else:book[side].pop(p,None)
        last=t
    else:raise ValueError('incomplete')
    bid,ask=max(book['bids']),min(book['asks'])
    need(bid<ask,'cross')
    return dict(book_ms=end,lag_ms=end-key,bid=bid,ask=ask,bid_lots=book['bids'][bid],ask_lots=book['asks'][ask])
def run():
    idx=read('raw195/index.json')
    ref={x['inputs_by_ms']:x for x in read('verify195/result.json')}
    with (root/'ALGO190.csv').open() as f:
        for x in csv.DictReader(f):
            k=int(x['inputs_by_ms'])
            r=ref.pop(k)
            need(r['h']==int(x['h']) and r['t']==int(x['t']) and not x['actual_received_ms'],'scope')
            if str(k) in idx:
                y=replay(k,idx.pop(str(k)))
                need(all(D(r[a])==b for a,b in y.items()),'cross-check')
            else:need(r['book_ms'] is None and r['t']==1798449300000,'missing')
            yield r
    need(not idx and not ref,'extra')
if __name__=='__main__':
    data=list(run())
    w=csv.DictWriter(sys.stdout,fieldnames=data[0],lineterminator='\n')
    w.writeheader()
    w.writerows(data)
