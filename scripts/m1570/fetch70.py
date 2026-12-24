import csv, io, json, sys, time, urllib.parse, urllib.request, zipfile
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime,timezone,timedelta
from functools import lru_cache

@lru_cache(None)
def archive(c,m):
    if not ('2021-12'<=m<'2026-12' and c.endswith('USDT') and c.isalnum()):
        raise ValueError((c,m))
    key=f'{c}/1h/{c}-1h-{m}.zip'
    for attempt in range(3):
        try:
            with urllib.request.urlopen('https://data.binance.vision/data/futures/um/monthly/klines/'+urllib.parse.quote(key),timeout=12) as res:
                with zipfile.ZipFile(io.BytesIO(res.read())) as z:
                    rows=csv.reader(z.read(z.namelist()[0]).decode().splitlines())
                    return {int(r[0]):float(r[7]) for r in rows if r and r[0].isdigit()}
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

if __name__=='__main__':
    i=int(sys.argv[1])
    with open('jobs.csv') as f:
        jobs=[(r["coin"],r["day"]) for r in csv.DictReader(f)]
    with ThreadPoolExecutor(5) as pool,open(f'bundle{i}.jsonl','w') as f:
        for x in pool.map(collect,jobs[i::8]):
            print(json.dumps(x,separators=(',',':'),allow_nan=False),file=f)
