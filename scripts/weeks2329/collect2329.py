"""Public Binance USD-M archives for fixed #2329 dates, no credentials."""
import csv,io,zipfile,sys,json,time,urllib.request,urllib.parse
from datetime import date,timedelta,datetime,timezone
from concurrent.futures import ThreadPoolExecutor
from functools import lru_cache

@lru_cache(None)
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

def gather(row):
    c,d,age=row
    day=date.fromisoformat(d)
    assert day+timedelta(days=5)<date(2026,12,1) and c.endswith('USDT') and '/' not in c
    start=(day-date(1970,1,1)).days*86400
    months={str(day+timedelta(days=i))[:7] for i in range(-1,6)}
    rates={t:v for m in months for t,v in read(c,'fundingRate',m).items() if -86400<=t-start<=432000}
    marks={t:v for m in months for t,v in read(c,'markPriceKlines',m).items() if t in rates}
    prior=str(day-timedelta(days=1))
    oi=read(c,'metrics',prior)
    book=read(c,'bookDepth',prior)
    times=[t for t,p in book if t.startswith(prior) and (t,-p) in book]
    depth=min(book[max(times),p] for p in [-1,1]) if times else None
    return [c,d,oi.get(prior+' 00:00:00'),oi.get(prior+' 23:45:00'),depth,
        sorted([(t-start)//3600,*v,marks.get(t)] for t,v in rates.items() if (t-start)%3600==0)]
if __name__=='__main__':
    i=int(sys.argv[1])
    with open('targets.csv') as f: jobs=list(csv.reader(f))[1:]
    with ThreadPoolExecutor(5) as pool,open(f'extra{i}.jsonl','w') as f:
        for x in pool.map(gather,jobs[i::8]): print(json.dumps(x,allow_nan=False),file=f)
