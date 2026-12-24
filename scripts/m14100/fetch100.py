import csv, io, json, sys, time, urllib.parse, urllib.request, zipfile
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime,timezone,timedelta
from functools import lru_cache

@lru_cache(40)
def archive(c,m):
    if not ('2021-12'<=m<'2026-12' and c.endswith('USDT') and c.isalnum()):
        raise ValueError((c,m))
    key=f'{c}/1h/{c}-1h-{m}.zip'
    for attempt in range(3):
        try:
            with urllib.request.urlopen('https://data.binance.vision/data/futures/um/monthly/klines/'+urllib.parse.quote(key),timeout=12) as res:
                with zipfile.ZipFile(io.BytesIO(res.read())) as z:
                    rows=csv.reader(z.read(z.namelist()[0]).decode().splitlines())
                    return {int(r[0]):list(map(float,r[1:5])) for r in rows if r and r[0].isdigit()}
        except Exception as exc:
            if attempt==2:
                print(key,type(exc).__name__)
            time.sleep(1)
    return {}

def collect(row):
    c,d=row
    t=datetime.fromisoformat(d).replace(tzinfo=timezone.utc)
    if d>='2026-11-26':
        raise ValueError(d)
    times=[t+timedelta(hours=i) for i in range(120)]
    return [c,d,[archive(c,str(h)[:7]).get(int(h.timestamp())*1000) for h in times]]

@lru_cache(60)
def read(c,k,t):
    period='daily' if len(t)==10 else 'monthly'
    f='1h' if k=='markPriceKlines' else ''
    key=f'{period}/{k}/{c}/'+('1h/' if f else '')+f'{c}-{f or k}-{t}.zip'
    for i in range(3):
        try:
            with urllib.request.urlopen('https://data.binance.vision/data/futures/um/'+urllib.parse.quote(key),timeout=12) as res:
                z=zipfile.ZipFile(io.BytesIO(res.read()))
                lines=z.read(z.namelist()[0]).decode('utf-8-sig').splitlines()
            if k=='metrics':
                return {r['create_time']:float(r['sum_open_interest']) for r in csv.DictReader(lines) if r['sum_open_interest']}
            if k=='bookDepth':
                return {(r['timestamp'],int(float(r['percentage']))):float(r['notional']) for r in csv.DictReader(lines) if abs(float(r['percentage']))==1}
            return {int(r[0])//1000:([int(r[1]),float(r[2])] if not f else float(r[1])) for r in csv.reader(lines) if r and r[0].isdigit()}
        except Exception as e:
            if getattr(e,'code',0)==404: break
            if i==2: print(key,type(e).__name__,flush=True)
            time.sleep(i+1)
    return {}

def minute(c,d):
    key=f'{c}/1m/{c}-1m-{d}.zip'
    for i in range(3):
        try:
            with urllib.request.urlopen('https://data.binance.vision/data/futures/um/daily/klines/'+urllib.parse.quote(key),timeout=12) as res:
                with zipfile.ZipFile(io.BytesIO(res.read())) as z:
                    r=next(r for r in csv.reader(z.read(z.namelist()[0]).decode().splitlines()) if r[0].isdigit())
                    return [int(r[0]),float(r[1]),float(r[5]),float(r[7])]
        except Exception:
            time.sleep(i+1)
    return None

def batch(items):
    result=[]
    for c,d,k in items:
        if not (c.isalnum() and c.endswith('USDT') and '2021-12-01'<=d<'2026-11-26'):
            raise ValueError(d)
        if k=='30':
            result.append([c,d,k,minute(c,d)])
            continue
        t=datetime.fromisoformat(d).replace(tzinfo=timezone.utc)
        sec=int(t.timestamp())
        months=sorted({d[:7],str(t+timedelta(days=5))[:7]})
        marks={ts:v for m in months for ts,v in read(c,'markPriceKlines',m).items()}
        rates=sorted([(ts-sec)//3600,*v,marks.get(ts)] for m in months for ts,v in read(c,'fundingRate',m).items()
                     if 0<=ts-sec<=432000 and (ts-sec)%3600==0)
        result.append([c,d,k,collect((c,d))[-1],rates])
    return result

if __name__=='__main__':
    i=int(sys.argv[1])
    groups={}
    with open('jobs.csv') as f:
        for row in csv.reader(f):
            groups.setdefault(row[0],[]).append(row)
    with ThreadPoolExecutor(5) as pool,open(f'days{i}.jsonl','w') as f:
        for group in pool.map(batch,list(groups.values())[i::8]):
            for x in group:
                print(json.dumps(x,separators=(',',':'),allow_nan=False),file=f)
