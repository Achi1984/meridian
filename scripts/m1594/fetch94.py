"""Daily and hourly bars from the public Bybit trade archive. No keys, no orders.

Usage: python fetch94.py OUT.jsonl.gz
"""
import csv, gzip, io, json, sys, time, urllib.error, urllib.request
from concurrent.futures import ThreadPoolExecutor
from datetime import date, timedelta
import numpy as np, pandas as pd

DAY = timedelta(days=1)


def load(coin, day):
    if day > date(2026, 1, 31): raise ValueError(day)
    url = f'https://public.bybit.com/trading/{coin}/{coin}{day}.csv.gz'
    for i in range(4):
        try:
            req = urllib.request.Request(url, headers={'User-Agent': 'Mozilla/5.0'})
            with urllib.request.urlopen(req, timeout=120) as r: return r.read()
        except urllib.error.HTTPError as e:
            if e.code == 404: return None
        except OSError: pass
        time.sleep(1 + i)
    raise RuntimeError(url)


def bars(raw, day):
    """[open, quote volume, 24 hourly OHLC or None] in time order."""
    x = pd.read_csv(io.BytesIO(raw), compression='gzip', usecols=['timestamp', 'price', 'foreignNotional'])
    x = x.sort_values('timestamp', kind='stable')
    t0 = pd.Timestamp(day).timestamp()
    x = x[(x.timestamp >= t0) & (x.timestamp < t0 + 86400)]
    if x.empty: return None
    h = ((x.timestamp - t0) // 3600).astype(int)
    g = x.price.groupby(h).agg(['first', 'max', 'min', 'last'])
    return [float(x.price.iloc[0]), float(x.foreignNotional.sum()), [g.loc[i].tolist() if i in g.index else None for i in range(24)]]


def job(a):
    coin, day = a
    raw = load(coin, day)
    return coin, str(day), None if raw is None else bars(raw, day)


if __name__ == '__main__':
    todo = []
    for r in csv.DictReader(open('coins.csv')):
        f = date.fromisoformat(r['first'])
        todo += [(r['coin'], f + i * DAY) for i in range(36) if str(f + i * DAY) <= r['last']]
    print(len(todo), 'files', flush=True)
    with ThreadPoolExecutor(8) as pool, gzip.open(sys.argv[1], 'wt') as f:
        for i, x in enumerate(pool.map(job, todo)):
            f.write(json.dumps(x, separators=(',', ':')) + '\n')
            if i % 500 == 0: print(i, flush=True)
    print('done', flush=True)
