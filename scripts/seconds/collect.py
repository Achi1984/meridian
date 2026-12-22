"""Public Bybit linear L2, replay from daily snapshot through final target."""
import csv, sys, struct, zlib, hashlib, urllib.request
try:
    import orjson as decoder
except ImportError:
    import json as decoder
import json
from datetime import datetime
from zoneinfo import ZoneInfo
from concurrent.futures import ThreadPoolExecutor

def lines(f, digest):
    header = f.read(30)
    if header[:4] != b'PK\x03\x04' or header[8]!=8:
        raise ValueError('zip')
    f.read(sum(struct.unpack_from('<HH',header,26)))
    dec = zlib.decompressobj(-15)
    tail = b''
    while chunk := f.read(131072):
        digest.update(chunk)
        *rows, tail = (tail+dec.decompress(chunk)).split(b'\n')
        yield from rows
        if dec.eof:
            break

def replay(rows, coin, start):
    targets=sorted(x*1000+y for x in (1,5,15,30,60,900) for y in (500,2000))
    bids,asks={},{}
    quotes={}
    valid=False
    last=u=None
    for row in rows:
        rec=decoder.loads(row)
        t=rec['ts']
        d=rec['data']
        if d['s']!=coin:
            raise ValueError('symbol')
        if rec['type']=='snapshot':
            bids.clear()
            asks.clear()
            valid=True
        elif u is None or d['u']!=u+1 or t<last or rec['type']!='delta':
            valid=False
        for book, levels in ((bids,d['b']),(asks,d['a'])):
            for px,q in levels:
                if float(q):
                    book[px]=q
                else:
                    book.pop(px,None)
        while targets and t>=start+targets[0]:
            key=targets.pop(0)
            b=sorted(bids.items(),key=lambda x:float(x[0]),reverse=True)[:10]
            a=sorted(asks.items(),key=lambda x:float(x[0]))[:10]
            ok=bool(valid and last and t-last<=1000 and t-start-key<=1000 and a and b and float(b[0][0])<float(a[0][0]))
            quotes[key]=dict(ok=ok,valid=valid,ts=t,prev=last,u=d['u'],b=b,a=a)
        if not targets:
            break
        last,u=t,d['u']
    return quotes

def fetch(pair):
    day,coin=pair
    start=int(datetime.fromisoformat(day+'T08:30').replace(tzinfo=ZoneInfo('America/New_York')).timestamp()*1000)
    errors=[]
    for depth in ([500,200] if day<'2025-08' else [200,500]):
        url=f'https://quote-saver.bycsi.com/orderbook/linear/{coin}/{day}_{coin}_ob{depth}.data.zip'
        h=hashlib.sha256()
        try:
            with urllib.request.urlopen(url,timeout=45) as f:
                quotes=replay(lines(f,h),coin,start)
            print(day,coin,len(quotes),sum(v['ok'] for v in quotes.values()),flush=True)
            return dict(day=day,coin=coin,start=start,url=url,prefix=h.hexdigest(),quotes=quotes)
        except Exception as e:
            errors.append(str(e))
    print(day,coin,errors,flush=True)
    return dict(day=day,coin=coin,start=start,errors=errors,quotes={})

if __name__=='__main__':
    i=int(sys.argv[1])
    jobs=[(r['day'],coin) for r in csv.DictReader(open('calendar.csv')) if r['day']>='2024' and r['score'] not in ('','0') for coin in ('BTCUSDT','ETHUSDT')]
    with ThreadPoolExecutor(3) as pool, open(f'books{i}.jsonl','wb') as out:
        for record in pool.map(fetch,jobs[i::4]):
            out.write(json.dumps(record,separators=(",",":")).encode()+b'\n')
            out.flush()
