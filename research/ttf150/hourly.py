"""Public Binance spot archive. Only request asset-months near target trades."""
import ast, csv, io, zipfile, subprocess, concurrent.futures
from datetime import date, timedelta, datetime, timezone
from pathlib import Path


def required():
    jobs = set()
    with open('../ttf90/weekly.csv') as f:
        for r in csv.DictReader(f):
            for k in ast.literal_eval(r['w']):
                for j in range(8):
                    day = date.fromisoformat(r['monday']) + timedelta(days=j)
                    if day.year<=2026:
                        jobs.add((k,str(day)[:7]))
    return sorted(jobs)


def get(job):
    k,month = job
    symbol = k+'USDT'
    name = f'{symbol}-1h-{month}'
    path = Path('hour',name+'.zip')
    if not path.exists():
        freq = 'daily' if len(month)>7 else 'monthly'
        url = f'https://data.binance.vision/data/spot/{freq}/klines/{symbol}/1h/{name}.zip'
        raw = subprocess.check_output(['curl','-fsSL','--max-time','20','--retry','1',url])
        path.write_bytes(raw)
    with zipfile.ZipFile(path) as z:
        rows = csv.reader(io.StringIO(z.read(name+'.csv').decode()))
        out = {}
        for r in rows:
            if not r[0].isdigit():
                continue
            t = int(r[0])
            dt = datetime.fromtimestamp(t/(1e6 if t>=10**15 else 1e3),timezone.utc)
            if dt.hour in (0,1):
                key = (k,dt.date(),dt.hour)
                if dt.minute or dt.second or dt.microsecond or key in out or not str(dt.date()).startswith(month):
                    raise ValueError(key)
                out[key] = float(r[1])
        return out


def fetch(job):
    try:
        return get(job)
    except Exception as exc:
        print(job,str(exc)[:100],flush=True)
        return {}


def collect():
    Path('hour').mkdir(exist_ok=True)
    jobs = required()
    with concurrent.futures.ThreadPoolExecutor(8) as pool:
        return {k:v for m in pool.map(fetch,jobs) for k,v in m.items()}


if __name__=='__main__':
    print(len(required()),flush=True)
    print(len(collect()))
