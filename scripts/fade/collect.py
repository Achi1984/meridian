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

import gzip
TIMES=(30,60,120,300,900)

def ladder(book,reverse):
    result=[]
    value=0
    for p in sorted(book,reverse=reverse):
        result.append((p,book[p]))
        value+=p*book[p]
        if len(result)>=5 and value>=2500:
            break
    return result

def replay(rows,coin,start):
    bids,asks={},{}
    valid=False
    last=u=None
    targets=[0]+[v for s in TIMES for v in (s*1000,s*1000+500)]+[1800500]
    quotes={}
    low=high=mid=None
    for row in rows:
        rec=decoder.loads(row)
        t=rec['ts']-start
        d=rec['data']
        if d['s']!=coin:
            raise ValueError('symbol')
        while targets and (t>targets[0] if targets[0]%1000==0 and targets[0] else t>=targets[0]):
            k=targets[0]
            if k%1000:
                break
            if not valid or last is None or k-last>1000 or mid is None:
                raise ValueError('stale signal')
            quotes[k]=dict(t=last,mid=mid,low=low,high=high,b=ladder(bids,True)[:5],a=ladder(asks,False)[:5])
            targets.pop(0)
        if rec['type']=='snapshot':
            bids.clear()
            asks.clear()
            valid=True
        elif u is None or d['u']!=u+1 or t<last or rec['type']!='delta':
            valid=False
        for book, levels in ((bids,d['b']),(asks,d['a'])):
            for px,q in levels:
                if float(q):
                    book[float(px)]=float(q)
                else:
                    book.pop(float(px),None)
        if t>=-2000:
            if not valid or t-last>1000 or max(bids)>=min(asks):
                raise ValueError('gap or crossed')
            if t<=900000:
                mid=(max(bids)+min(asks))/2
                if t>=0:
                    low=min(mid,low or mid)
                    high=max(mid,high or mid)
            if targets[0]%1000 and t>=targets[0]:
                quotes[targets.pop(0)]=dict(t=t,b=ladder(bids,True),a=ladder(asks,False))
                if not targets:
                    return quotes
        last,u=t,d['u']
    raise ValueError('short book archive')

def tape(f,start,quotes):
    volume=[0.,0.]
    windows={s:dict(sell=None,buy=None) for s in TIMES}
    with gzip.GzipFile(fileobj=f) as gz:
        header=gz.readline().lower().strip().split(b',')
        idx=[header.index(k) for k in (b'timestamp',b'side',b'size',b'price')]
        tail=b''
        while chunk:=gz.read(1024*1024):
            *rows,tail=(tail+chunk).split(b'\n')
            if float(rows[-1].split(b',',1)[0])*1000<start-301000:
                continue
            for line in rows:
                cells=line.split(b',')
                ts,side,q,p=[cells[i] for i in idx]
                t=round(float(ts)*1000)-start
                if t>910000:
                    return dict(vol=volume,windows=windows)
                if -300000<=t<30000:
                    volume[int(t>=0)]+=float(p)*float(q)
                for s in TIMES:
                    a=quotes[s*1000+500]['t']
                    if a<t<=a+5000:
                        w=windows[s]
                        if side==b'Sell':
                            w['sell']=min(float(p),w['sell'] or float(p))
                        elif side==b'Buy':
                            w['buy']=max(float(p),w['buy'] or float(p))
                        else:
                            raise ValueError('side')
    raise ValueError('short tape')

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
            tape_url=f'https://public.bybit.com/trading/{coin}/{coin}{day}.csv.gz'
            with urllib.request.urlopen(tape_url,timeout=60) as f:
                data=tape(f,start,quotes)
            print(day,coin,data['vol'],flush=True)
            return dict(day=day,coin=coin,start=start,url=url,prefix=h.hexdigest(),quotes=quotes,tape=data)
        except Exception as e:
            errors.append(str(e))
    print(day,coin,errors,flush=True)
    return dict(day=day,coin=coin,start=start,errors=errors,quotes={})

if __name__=='__main__':
    i=int(sys.argv[1])
    jobs=[(r['day'],coin) for r in csv.DictReader(open('calendar.csv')) if r['day']>='2024' for coin in ('BTCUSDT','ETHUSDT')]
    with ThreadPoolExecutor(3) as pool, open(f'books{i}.jsonl','wb') as out:
        for record in pool.map(fetch,jobs[i::6]):
            out.write(json.dumps(record,separators=(",",":")).encode()+b'\n')
            out.flush()
