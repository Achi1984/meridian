"""M19.64. Binance contract counts and the most recent settled OKX rate."""
import sys, csv, hashlib, json
from bisect import bisect_left
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
P=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(P/'m19'),str(P/'m194'/'context')]
from ledger import guard
from context import MIN, END, day, oi_data, fetch, verify

def dates(times):
    guard(*times)
    if not times or any(t%(15*MIN) or t+240*MIN>=END for t in times):
        raise ValueError('calendar')
    return sorted({day(t+m*MIN) for t in times for m in (-5,235)})

def funding_data(root):
    guard()
    pins=json.loads((P/'m194'/'pins.json').read_text())
    def read(name):
        data=(root/name).read_bytes()
        if hashlib.sha256(data).hexdigest()!=pins[name]:raise ValueError(name)
        return json.loads(data)
    original=read('ALGO_actual_times.json')
    # From 2024 the maximum observed normalization lag is seven seconds.
    # A full minute buffer does not cross another 15-minute decision time.
    rates={original.get(k,int(k)+(MIN if int(k)>=1704067200000 else 0)):v
           for k,v in read('ALGO.json')['rates'].items()}
    guard(*rates)
    return sorted(rates),rates

def point(t,oi,keys,rates):
    end=t+240*MIN
    idx=bisect_left(keys,end)-1
    if idx<0 or end-keys[idx]>480*MIN:raise ValueError('stale rate')
    return dict(oi=oi[t+235*MIN]/oi[t-5*MIN]-1,funding=rates[keys[idx]])

def interest(times,root=Path('/tmp/m194'),cache=Path('/tmp/m194ctx')):
    times=list(times)
    days=dates(times)
    oi=oi_data(cache,days)
    keys,rates=funding_data(root)
    return {t:point(t,oi,keys,rates) for t in times}

if __name__=='__main__':
    guard()
    times=[int(x['signal']) for x in csv.DictReader((P/'m195'/'signals.csv').read_text().splitlines())]
    cache=Path('/tmp/m194ctx')
    cache.mkdir(exist_ok=True)
    jobs=[(cache,'metrics',d) for d in dates(times)]
    with ThreadPoolExecutor(6) as pool:
        if not all(pool.map(fetch,jobs)) or not all(pool.map(verify,jobs)):raise ValueError('archives')
    values=interest(times)
    print(len(jobs),len(values),sum(v['oi']>0 for v in values.values()),sum(v['funding']<=0 for v in values.values()))
