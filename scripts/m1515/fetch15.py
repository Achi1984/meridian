"""Public Binance USD-M daily bars from monthly archives. D15–28 only."""
import csv,io,sys,time,json,zipfile,urllib.parse,urllib.request
from concurrent.futures import ThreadPoolExecutor
from datetime import date,timedelta

def get(c,m):
    key=urllib.parse.quote(f'{c}/1d/{c}-1d-{m}.zip')
    for attempt in range(3):
        try:
            with urllib.request.urlopen('https://data.binance.vision/data/futures/um/monthly/klines/'+key,timeout=15) as f:
                with zipfile.ZipFile(io.BytesIO(f.read())) as z:
                    rows=csv.reader(z.read(z.namelist()[0]).decode().splitlines())
                    return {int(a[0]):[float(a[7]),float(a[10])] for a in rows if a and a[0].isdigit()}
        except Exception:
            time.sleep(attempt+1)
    return {}

def collect(r):
    c,d=r
    if not c.isalnum() or not c.endswith('USDT') or not '2021-12-01'<=d<='2026-11-25':
        raise ValueError(r)
    days=[date.fromisoformat(d)-timedelta(days=i) for i in range(15,1,-1)]
    values={t:v for m in sorted(set(str(day)[:7] for day in days)) for t,v in get(c,m).items()}
    return [c,d,[values.get((day-date(1970,1,1)).days*86400000) for day in days]]

if __name__=='__main__':
    i=int(sys.argv[1])
    with open('jobs.csv') as f: jobs=list(csv.reader(f))[1:]
    with ThreadPoolExecutor(4) as pool,open(f'flow{i}.jsonl','w') as f:
        for x in pool.map(collect,jobs[i::8]):
            print(json.dumps(x,allow_nan=False),file=f)
