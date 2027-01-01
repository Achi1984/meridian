"""One-off first-minute quotes from public Binance monthly archives."""
import csv,sys,json
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'guide360'))
from fetch360 import COINS,fetch,utc

def collect(y):
    out={}
    hashes={}
    for m in range(1,12):
        path=f'monthly/klines/{symbol}/1m/{symbol}-1m-{y}-{m:02}'
        data,hashes[path]=fetch(path)
        for r in csv.reader(data):
            if not r[0].isdigit():
                continue
            t=int(r[0])//1000
            if t%1800==0:
                o,h,l,c,v=map(float,r[1:6])
                assert 0<l<=min(o,c)<=max(o,c)<=h and v>=0 and t not in out
                out[t]=(o,h,l,v)
    assert sorted(out)==list(range(utc(y),utc(y,12),1800))
    return y,hashes,out

if __name__=='__main__':
    symbol=COINS[int(sys.argv[1])]+'USDT'
    with ThreadPoolExecutor(3) as pool:
        for record in pool.map(collect,range(2024,2027)):
            print(json.dumps(record,separators=(',',':')))
