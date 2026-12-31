"""Optional regeneration from public OKX mark-price candles. Output to a new file."""
import csv, json, time, sys
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
import subprocess
ROOT = Path(__file__).resolve().parents[1]
MIN = 60000


def required():
    keys = set()
    with (ROOT/'qf31/allocation.csv').open() as f:
        for t in csv.DictReader(f):
            asset = t['arm'].split('-')[0]
            keys.update((asset,m) for m in range(int(t['start']),int(t['end']),MIN))
    return keys


def query(task):
    asset,end = task
    url = ('https://www.okx.com/api/v5/market/history-mark-price-candles?instId='+
           asset+'-USDT-SWAP&bar=1m&after='+str(end)+'&limit=100')
    for attempt in range(5):
        try:
            obj = json.loads(subprocess.check_output(["curl","-fsS","--max-time","30",url]))
            if obj['code']!='0' or not obj['data']:
                raise ValueError(str(obj)[:100])
            return asset,obj['data']
        except Exception:
            if attempt==4:
                raise
            time.sleep(2**attempt)


def main(dest):
    need = required()
    tasks = []
    for asset in ['ALGO','WLD']:
        end = 0
        for m in sorted((m for a,m in need if asset==a),reverse=True):
            if not end or m<end-100*MIN:
                end = m+MIN
                tasks.append((asset,end))
    data = {}
    print(len(need),len(tasks),flush=True)
    with ThreadPoolExecutor(max_workers=5) as pool:
        for asset,rows in pool.map(query,tasks):
            for r in rows:
                key = asset,int(r[0])
                if key in need:
                    if r[-1]!='1' or key in data and data[key]!=r[1:5]:
                        raise ValueError(key)
                    data[key] = r[1:5]
    if set(data)!=need:
        raise ValueError(len(need-set(data)))
    with open(dest,'x',newline='') as f:
        w = csv.writer(f,lineterminator='\n')
        w.writerow(['asset','ms','open','high','low','close'])
        for key in sorted(need):
            w.writerow([*key,*data[key]])


if __name__=='__main__':
    main(sys.argv[1])
