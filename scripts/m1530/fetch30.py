"""Public historical USD-M data only, no keys."""
import csv,sys,io,json,zipfile,urllib.request,urllib.parse,time
from concurrent.futures import ThreadPoolExecutor
from datetime import date,timedelta

def get(c,d,k):
    assert d<date(2026,12,1) and c.endswith('USDT') and '/' not in c
    key=urllib.parse.quote(f'{k}/{c}/{c}-{k}-{d}.zip')
    for i in range(3):
        try:
            with urllib.request.urlopen('https://data.binance.vision/data/futures/um/daily/'+key,timeout=12) as res:
                z=zipfile.ZipFile(io.BytesIO(res.read()))
            rows=csv.DictReader(z.read(z.namelist()[0]).decode('utf-8-sig').splitlines())
            if k=='metrics':
                return {r['create_time']:float(r['sum_open_interest']) for r in rows if r['create_time'].endswith(':45:00') and r['sum_open_interest']}
            b={(r['timestamp'],int(float(r['percentage']))):float(r['notional']) for r in rows if abs(float(r['percentage']))==1}
            t=max(t for t,p in b if t.startswith(str(d)) and (t,-p) in b)
            return min(b[t,1],b[t,-1])
        except Exception as e:
            if getattr(e,'code',0)==404:break
            time.sleep(i+1)
    return None

def collect(item):
    c,day=item
    d=date.fromisoformat(day)
    return [c,day,[get(c,d+timedelta(days=i),'metrics') for i in [-4,-2,-1,0,1,2,3,4]],
        [get(c,d-timedelta(days=i),'bookDepth') for i in range(2,7)]]

if __name__=='__main__':
    i=int(sys.argv[1])
    with open('jobs.csv') as f: jobs=list(csv.reader(f))[1:]
    with ThreadPoolExecutor(5) as pool,open(f'metrics{i}.jsonl','w') as f:
        for x in pool.map(collect,jobs[i::8]):print(json.dumps(x,allow_nan=False),file=f)
