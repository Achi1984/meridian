"""Additional depth check of unresolved month-first exits only."""
from check210 import load
from tape210 import ThreadPoolExecutor,emit,json,datetime,timezone
import csv,gzip
from urllib.request import urlopen
from io import TextIOWrapper

def fetch(x):
    ms,d,qty,*_=x['book']
    date=datetime.fromtimestamp(ms/1000,timezone.utc)
    url=f'https://datasets.tardis.dev/v1/binance-futures/book_snapshot_5/{date:%Y/%m/%d}/SOLUSDT.csv.gz'
    best=None
    try:
        with urlopen(url,timeout=60) as f,gzip.GzipFile(fileobj=f) as gz:
            it=csv.reader(TextIOWrapper(gz,encoding='utf-8-sig'))
            h=next(it)
            i,j=h.index('timestamp'),h.index('local_timestamp')
            for row in it:
                a,b=int(row[i]),int(row[j])
                if ms*1000-1000000<=min(a,b)<=max(a,b)<=ms*1000:
                    if best is None or (max(a,b),b)>=best[:2]:
                        best=max(a,b),b,dict(zip(h,row))
        if not best:return [ms,'stale']
        r=best[-1]
        assert r['exchange']=='binance-futures' and r['symbol']=='SOLUSDT'
        assert 0<float(r['bids[0].price'])<float(r['asks[0].price'])
        side='asks' if d==1 else 'bids'
        levels=[]
        for i in range(5):
            p,q=[float(r[f'{side}[{i}].{key}']) for key in ('price','amount')]
            assert 0<p<float('inf') and 0<q<float('inf') and (not levels or d*(p-levels[-1][0])>0)
            levels.append([p,q])
            if sum(z[1] for z in levels)>=qty:break
        return [ms,d,qty,r['timestamp'],r['local_timestamp'],levels]
    except Exception as e:return [ms,repr(e)]

if __name__=='__main__':
    targets=[]
    for x in load().values():
        ms,d,qty,age,b,a,bq,aq=x['book']
        if datetime.fromtimestamp(ms/1000,timezone.utc).day==1 and (age is None or (aq if d==1 else bq)<qty):
            targets.append(x)
    assert len(targets)==4
    with ThreadPoolExecutor(2) as pool:
        emit('depth.json',json.dumps(list(pool.map(fetch,targets))))
