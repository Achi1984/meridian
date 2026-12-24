"""Public Binance USD-M daily bookDepth. Positive percentage bands only.

Each retained snapshot is the last in a UTC minute. These aggregate
notionals cannot identify best ask, spread, queue position or fill price.
"""
import bisect
import csv
from concurrent.futures import ThreadPoolExecutor
from datetime import date, datetime, timedelta, timezone
import gzip
import hashlib
import io
import json
import math
from pathlib import Path
import sys
import time
import urllib.parse
import urllib.request
import zipfile

HERE = Path(__file__).resolve().parent
BASE = 'https://data.binance.vision/data/futures/um/daily/bookDepth/'


def cohort():
    keys = set()
    for bp in (10, 20):
        with (HERE.parent/'ok70'/f'Binance_both_{bp}.csv').open() as f:
            keys.update((r['coin'], r['day']) for r in csv.DictReader(f))
    with (HERE.parent/'events2329.csv').open() as f:
        allowed = {(r['coin'],r['day']) for r in csv.DictReader(f)
                   if r['age']=='7' and r['phase']=='flat'}
    if not keys or not keys <= allowed:
        raise ValueError('unexpected instruments')
    return sorted(keys)


def fetch(c, day):
    if not c.isalnum() or not c.endswith('USDT') or not '2021-11-30'<=day<='2026-11-30':
        raise ValueError('scope')
    url = BASE + urllib.parse.quote(f'{c}/{c}-bookDepth-{day}.zip')
    for n in range(3):
        try:
            with urllib.request.urlopen(url,timeout=18) as res:
                payload=res.read(16_000_001)
            if len(payload)>16_000_000: raise ValueError('archive too large')
            return payload
        except OSError as e:
            if n==2 or getattr(e,'code',0) in (403,404): raise
            time.sleep(2**n)


def extract(payload, day, offset):
    # Aggregate +1%, ..., +5% at exactly the same timestamp.
    rows={}
    with zipfile.ZipFile(io.BytesIO(payload)) as z:
        info,=z.infolist()
        if info.file_size>128_000_000: raise ValueError('large CSV')
        with z.open(info) as raw:
            for r in csv.DictReader(io.TextIOWrapper(raw,encoding='utf-8-sig')):
                pct=float(r['percentage'])
                if pct not in (1,2,3,4,5): continue
                stamp=r['timestamp']
                if not stamp.startswith(day): continue
                x=float(r['notional'])
                if not math.isfinite(x) or x<0: raise ValueError('notional')
                values=rows.setdefault(stamp,[None]*5)
                j=int(pct)-1
                if values[j] is not None and values[j]!=x: raise ValueError('duplicate')
                values[j]=x
    if not rows: raise ValueError('empty archive')
    out={}
    for stamp,bands in rows.items():
        t=datetime.fromisoformat(stamp)
        if t.tzinfo is not None and t.utcoffset()!=timedelta(0): raise ValueError('timezone')
        sec=offset*86400+t.hour*3600+t.minute*60+t.second+t.microsecond/1e6
        if not -240<=sec<432000: continue
        k=int(sec//60)
        if k not in out or sec>out[k][0]: out[k]=[sec,*bands]
    return [out[k] for k in sorted(out)]


def collect(job):
    c,d=job
    start=date.fromisoformat(d)
    if not '2021-12-01'<=d<='2026-11-25': raise ValueError('cutoff')
    record=dict(coin=c,day=d,snapshots=[],sources={},errors={})
    for j in range(-1,5):
        day=str(start+timedelta(days=j))
        try:
            payload=fetch(c,day)
            record['sources'][day]=hashlib.sha256(payload).hexdigest()
            record['snapshots'].extend(extract(payload,day,j))
        except Exception as e:
            record['errors'][day]=repr(e)[:160]
    return record


def prior(record, minute):
    if not 1<=minute<=7200: raise ValueError('minute')
    t=minute*60
    a=record['snapshots']
    i=bisect.bisect_left(a,[t])-1
    if i<0 or t-a[i][0]>300: return None
    return a[i]


if __name__=='__main__':
    i=int(sys.argv[1])
    if not 0<=i<4: raise ValueError('shard')
    with gzip.open(HERE/f'books{i}.gz','wt',compresslevel=3) as f, ThreadPoolExecutor(4) as pool:
        for record in pool.map(collect,cohort()[i::4]):
            print(json.dumps(record,separators=(',',':'),allow_nan=False),file=f)
