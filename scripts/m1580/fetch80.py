"""Public Binance USD-M archives: 1h klines, funding and 1h mark prices, day 0-20.

Usage: python fetch80.py OUTFILE. Reads panels in ../m1485. Nothing from December 2026 on.
"""
import csv, gzip, glob, io, json, sys, time, urllib.error, urllib.parse, urllib.request, zipfile
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta, timezone
from functools import lru_cache
import pandas as pd

HOURS, LIMIT = 480, datetime(2026, 12, 1, tzinfo=timezone.utc)

@lru_cache(3000)
def table(kind, coin, month):
    if not '2021-12' <= month < '2026-12':
        raise ValueError(month)
    leaf = '1h/' if kind != 'fundingRate' else ''
    name = '1h' if leaf else kind
    key = f'{kind}/{coin}/{leaf}{coin}-{name}-{month}.zip'
    url = 'https://data.binance.vision/data/futures/um/monthly/' + urllib.parse.quote(key)
    for attempt in range(4):
        try:
            with urllib.request.urlopen(url, timeout=20) as res:
                z = zipfile.ZipFile(io.BytesIO(res.read()))
            return [r for r in csv.reader(z.read(z.namelist()[0]).decode().splitlines()) if r and r[0].isdigit()]
        except urllib.error.HTTPError as e:
            if e.code == 404:
                return []
        except Exception:
            pass
        time.sleep(1 + attempt)
    raise RuntimeError(key)

def collect(job):
    coin, day = job
    t0 = datetime.fromisoformat(day).replace(tzinfo=timezone.utc)
    end = min(t0 + timedelta(hours=HOURS), LIMIT - timedelta(hours=1))
    base = int(t0.timestamp())
    hours = int((end.timestamp() - base) // 3600)
    months = sorted({str(t0 + timedelta(hours=h))[:7] for h in range(hours + 1)})
    bars = [None] * (hours + 1)
    marks, rates = {}, []
    for m in months:
        for r in table('klines', coin, m):
            h = (int(r[0]) // 1000 - base) // 3600
            if 0 <= h <= hours:
                bars[h] = [float(v) for v in r[1:5]] + [float(r[7])]
        for r in table('markPriceKlines', coin, m):
            h = (int(r[0]) // 1000 - base) // 3600
            if 0 <= h <= hours:
                marks[h] = float(r[1])
        for r in table('fundingRate', coin, m):
            h = round((int(r[0]) / 1000 - base) / 3600)
            if 0 <= h <= hours:
                rates.append([h, int(r[1]), float(r[2])])
    return [coin, day, bars, [[h, n, v, marks.get(h)] for h, n, v in sorted(rates)]]

if __name__ == '__main__':
    x = pd.concat([pd.read_csv(p) for p in glob.glob('../m1485/panel????.csv')])
    x = x[x.age.isin([7, 30]) & (x.status == 'ok')]
    jobs = sorted(zip(x.coin, x.day))
    with ThreadPoolExecutor(12) as pool, gzip.open(sys.argv[1], 'wt') as f:
        for item in pool.map(collect, jobs):
            f.write(json.dumps(item, separators=(',', ':')) + '\n')
    print(len(jobs), 'events')
