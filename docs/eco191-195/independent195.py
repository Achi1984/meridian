"""ECO192 independent inspection of pre-booking data. No order inference.
Scan from the selected timestamp backwards. Only the last size per price counts.
"""
import csv,gzip,json
from pathlib import Path
from decimal import Decimal
from bisect import bisect_right
ROOT=Path(__file__).resolve().parents[1]
def need(test):
    if not test:raise ValueError('inconsistent ALGO evidence')
def inspect(key,path):
    with gzip.open(path) as f: stream=[json.loads(line) for line in f]
    times=[int(x['ts']) for x in stream]
    need(all(x['instId']=='ALGO-USDT-SWAP' and x['action']==('snapshot' if i==0 else 'update') for i,x in enumerate(stream)))
    need(times==sorted(times) and 1796083200000<=times[0]<=key+1000<times[-1]<1798758000000)
    begin=bisect_right(times,key+1000)
    selected=times[begin]
    stop=bisect_right(times,selected)
    need(stop==len(times)-1 and times[begin-1]<=key+1000<selected<times[stop])
    result={'book_ms':selected,'lag_ms':selected-key}
    for side,top in [('bid',max),('ask',min)]:
        prices={}
        for i in range(stop-1,-1,-1):
            for price,size,*_ in reversed(stream[i][side+'s']):
                p,q=Decimal(price),Decimal(size)
                need(p.is_finite() and q.is_finite() and p>0 and q>=0)
                prices.setdefault(p,q)
        best=top(p for p,q in prices.items() if q>0)
        result[side]=str(best)
        result[side+'_lots']=str(prices[best])
    need(Decimal(result['bid'])<Decimal(result['ask']))
    return result
def run():
    data=[]
    with (ROOT/'ALGO190.csv').open() as f:
        for x in csv.DictReader(f):
            t=int(x['t'])
            key=int(x['inputs_by_ms'])
            need(1796083200000<=t<key<1798758000000 and key-t==int(x['lag_ms']) and not x['actual_received_ms'])
            path=ROOT/'raw195'/f'{key}.gz'
            item={'h':int(x['h']),'t':t,'inputs_by_ms':key}
            if path.exists():item.update(inspect(key,path))
            else:
                need(t==1798449300000)
                item.update(book_ms=None,lag_ms=None,bid=None,ask=None,bid_lots=None,ask_lots=None)
            data.append(item)
    need(len(data)==len(set(x['inputs_by_ms'] for x in data))==11)
    need({int(p.stem) for p in (ROOT/'raw195').glob('*.gz')}=={x['inputs_by_ms'] for x in data if x['book_ms']})
    return data
if __name__=='__main__':print(json.dumps(run(),indent=2))
