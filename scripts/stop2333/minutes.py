"""Read-only public archive. Retain the first crossing and validate every minute."""
import csv,io,sys,json,time,zipfile,urllib.request,urllib.parse
from datetime import date,timedelta
from concurrent.futures import ThreadPoolExecutor
from decimal import Decimal as D

def fetch(c,d):
    name=f'{c}/1m/{c}-1m-{d}.zip'
    for attempt in range(4):
        try:
            url='https://data.binance.vision/data/futures/um/daily/klines/'+urllib.parse.quote(name)
            with urllib.request.urlopen(url,timeout=18) as res:
                z=zipfile.ZipFile(io.BytesIO(res.read()))
            rows=csv.reader(z.read(z.namelist()[0]).decode('utf-8-sig').splitlines())
            return [(int(r[0]),r[1],r[2]) for r in rows if r and r[0].isdigit()]
        except Exception as exc:
            if getattr(exc,'code',0)==404 or attempt==3: raise
            time.sleep(2**attempt)

def extract(row):
    c,d,x,y=row
    day=date.fromisoformat(d)
    assert day+timedelta(days=5)<date(2026,12,1) and c.endswith('USDT') and '/' not in c
    try:
        start=(day-date(1970,1,1)).days*86400000
        bars=[]
        for i in range(5):
            bars.extend(fetch(c,str(day+timedelta(days=i))))
        if len(bars)!=7200 or D(bars[0][1])!=D(x): raise ValueError('coverage or open')
        hit=None
        for i,(stamp,o,h) in enumerate(bars):
            if stamp!=start+60000*i or not D(h)>=D(o)>0: raise ValueError('bar')
            if hit is None and D(h)>=D(x)*D('1.10'):
                hit=[i,o,h,bars[i+1][1] if i<7199 else y]
        return [c,d,hit,'']
    except Exception as exc:
        return [c,d,None,str(exc)[:100]]

if __name__=='__main__':
    i=int(sys.argv[1])
    with open('input.csv') as f: jobs=list(csv.reader(f))[i::8]
    with ThreadPoolExecutor(5) as pool,open(f'paths{i}.jsonl','w') as out:
        for r in pool.map(extract,jobs): print(json.dumps(r),file=out)
