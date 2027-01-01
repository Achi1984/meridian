"""Rebuild ALGO-USDT-SWAP from public OKX archives using Python 3.12."""
import csv
import hashlib
import io
import json
import math
import sys
import time
import zipfile
from datetime import datetime
from pathlib import Path
from urllib.request import urlopen
from zoneinfo import ZoneInfo

END = 1797811200000  # 21 Dec 2026 UTC exclusive
START = END - 365 * 86400000
STEP = 900000
INST = 'ALGO-USDT-SWAP'
DIGEST = '4128f5f4d1730e23bffa98c56763257ad1abede4f88f4fc27d7a6ec0a52028af'


def guard():
    if datetime.now(ZoneInfo('Europe/Vienna')).year >= 2027:
        raise ValueError('2027 locked')


def read(cache, name, url):
    guard()
    file = cache / name
    if not file.exists():
        time.sleep(0.55)
        guard()
        with urlopen(url, timeout=30) as reply:
            content = reply.read()
        if not name.endswith('.zip'):
            obj = json.loads(content)
            if obj['code'] != '0':
                raise ValueError(name)
            content = json.dumps(obj['data']).encode()
        file.write_bytes(content)
    return file.read_bytes()


def rebuild(cache):
    guard()
    bars, rates = {}, {}
    root = 'https://www.okx.com/api/v5/'
    for i in range(117):
        url = (root + f'market/history-candles?instId={INST}&bar=15m'
               f'&after={END-i*300*STEP}&limit=300')
        for b in json.loads(read(cache, f'bar-{i}', url)):
            k = int(b[0])
            if START <= k < END:
                if k in bars or b[-1] != '1':
                    raise ValueError(k)
                o, h, l, c, v = map(float, b[1:6])
                if not (0 < l <= min(o,c) <= max(o,c) <= h and v >= 0):
                    raise ValueError(k)
                bars[k] = dict(time=k, open=o, high=h, low=l, close=c, volume=v)
    for i in range(3):
        url = (root + f'public/funding-rate-history?instId={INST}'
               f'&after={END-i*100*32*STEP}&limit=100')
        for r in json.loads(read(cache, f'rate-{i}', url)):
            k = int(r['fundingTime'])
            if r['instId'] != INST or k in rates or not START <= k < END:
                raise ValueError(k)
            rates[k] = float(r['realizedRate'])
    overlap = 0
    for month in ['2025-12'] + [f'2026-{m:02}' for m in range(1,12)]:
        name = f'{INST}-fundingrates-{month}.zip'
        url = ('https://static.okx.com/cdn/okex/traderecords/swaprates/monthly/'
               + month.replace('-', '') + '/' + name + '?v=1001')
        with zipfile.ZipFile(io.BytesIO(read(cache, name, url))) as z:
            member, = z.namelist()
            for row in csv.DictReader(io.StringIO(z.read(member).decode())):
                k = int(row['funding_time'])
                if START <= k < END:
                    value = float(row['funding_rate'])
                    if row['instrument_name'] != INST or rates.get(k, value) != value:
                        raise ValueError(k)
                    overlap += int(k in rates)
                    rates[k] = value
    if (set(bars) != set(range(START,END,STEP)) or
            set(rates) != set(range(START,END,32*STEP)) or
            not all(map(math.isfinite,rates.values()))):
        raise ValueError('coverage')
    data = json.dumps(dict(bars=[bars[k] for k in sorted(bars)],
                           rates={k:rates[k] for k in sorted(rates)})).encode()
    if hashlib.sha256(data).hexdigest() != DIGEST:
        raise ValueError('source changed')
    print(len(bars), len(rates), overlap, DIGEST)
    return data


if __name__ == '__main__':
    guard()
    directory = Path(sys.argv[1])
    directory.mkdir(parents=True, exist_ok=True)
    data = rebuild(directory)
    guard()
    (directory / 'annual.json').write_bytes(data)
