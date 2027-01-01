"""Public historical data only, no trading credentials."""
import csv,io,sys,json,time,zipfile,urllib.request,urllib.parse,gzip
from datetime import date,timedelta
from concurrent.futures import ThreadPoolExecutor
from functools import lru_cache

@lru_cache(maxsize=64)
def fetch(c,d,kind='klines'):
    unit='daily' if len(d)==10 else 'monthly'
    frame={'klines':'1m','fundingRate':'','markPriceKlines':'1h'}[kind]
    name=f'{unit}/{kind}/{c}/'+(frame+'/' if frame else '')+f'{c}-{frame or kind}-{d}.zip'
    for attempt in range(4):
        try:
            url='https://data.binance.vision/data/futures/um/'+urllib.parse.quote(name)
            with urllib.request.urlopen(url,timeout=18) as res:
                z=zipfile.ZipFile(io.BytesIO(res.read()))
            rows=csv.reader(z.read(z.namelist()[0]).decode('utf-8-sig').splitlines())
            return [r for r in rows if r and r[0].isdigit()]
        except Exception as exc:
            if getattr(exc,'code',0)==404 or attempt==3: raise
            time.sleep(2**attempt)

def extract(row):
    c,d,hedge=row
    day=date.fromisoformat(d)
    assert day+timedelta(days=5)<date(2026,12,1) and c.endswith('USDT') and '/' not in c
    try:
        start=(day-date(1970,1,1)).days*86400000
        dates=[str(day+timedelta(days=i)) for i in range(6)]
        def series(symbol,idx):
            bars=[r for t in dates[:5] for r in fetch(symbol,t)]
            assert len(bars)==7200 and all(int(r[0])==start+60000*i for i,r in enumerate(bars))
            return [[float(r[k]) for k in idx] for r in bars]
        a=series(c,[1,2,3,4,7,10])
        eth=events=[]
        if hedge=='1':
            eth=[v[0] for v in series('ETHUSDT',[1])]
            months=sorted({t[:7] for t in dates})
            def monthly(kind):
                return {int(r[0])//1000*1000:r for m in months for r in fetch('ETHUSDT',m,kind)
                        if start<=int(r[0])//1000*1000<=start+432000000}
            marks=monthly('markPriceKlines')
            events=[[(t-start)//60000,int(r[1]),float(r[2]),float(marks[t][1])] for t,r in sorted(monthly('fundingRate').items())]
            assert [v[0] for v in events]==list(range(0,7201,480))
        return [c,d,a,eth,events,'']
    except Exception as exc:
        return [c,d,[],[],[],repr(exc)[:150]]

if __name__=='__main__':
    i=int(sys.argv[1])
    with open('jobs.csv') as f: jobs=list(csv.reader(f))[i::8]
    with ThreadPoolExecutor(5) as pool,gzip.open(f'raw{i}.gz','wt',compresslevel=3) as out:
        for r in pool.map(extract,jobs): print(json.dumps(r,separators=(',',':')),file=out)
