"""Exploratory price-only breakout plus historical funding. No trading APIs."""
import csv
import hashlib
import io
import json
import math
import statistics
import urllib.request
import zipfile
from datetime import datetime, timezone
from concurrent.futures import ThreadPoolExecutor

STEP = 14400
ROOT = 'https://data.binance.vision/data/futures/um/monthly/'


def month(symbol, year, m, kind):
    stem = f'{symbol}-{kind}-{year}-{m:02}'
    folder = f'klines/{symbol}/4h' if kind == '4h' else f'fundingRate/{symbol}'
    url = f'{ROOT}{folder}/{stem}.zip'
    with urllib.request.urlopen(url, timeout=15) as response:
        raw = response.read(4000000)
    with zipfile.ZipFile(io.BytesIO(raw)) as archive:
        lines = archive.read(stem + '.csv').decode().splitlines()
    rows = list(csv.reader(lines))
    if not rows[0][0].isdigit():
        rows.pop(0)
    return rows, hashlib.sha256(raw).hexdigest()


def stamp(y, m):
    return int(datetime(y, m, 1, tzinfo=timezone.utc).timestamp())


def load(symbol, year):
    bars, rates, hashes = [], [], []
    months = 11 if year == 2026 else 12
    for m in range(1, months+1):
        for kind in ('4h', 'fundingRate'):
            rows, digest = month(symbol, year, m, kind)
            hashes.append(digest)
            for row in rows:
                t = int(row[0])
                if kind == '4h':
                    o,h,l,c,v = map(float, row[1:6])
                    if not (t % 1000 == 0 and 0 < l <= min(o,c) <= max(o,c) <= h
                            and v > 0 and all(math.isfinite(x) for x in (o,h,l,c,v))):
                        raise ValueError('OHLCV')
                    bars.append((t//1000,o,h,l,c))
                else:
                    rate = float(row[2])
                    if int(row[1]) != 8 or not abs(rate) < 1 or t % 28800000 > 60000:
                        raise ValueError('funding interval')
                    rates.append((t//28800000*28800,rate))
    end = stamp(year+1,1) if months == 12 else stamp(year,12)
    for data, step in ((bars,STEP),(rates,2*STEP)):
        if [r[0] for r in data] != list(range(stamp(year,1),end,step)):
            raise ValueError('missing or duplicate intervals')
    return bars, dict(rates), hashlib.sha256(''.join(hashes).encode()).hexdigest()


def replay(bars, rates):
    trades, side, last = [], 0, None
    for i, (t,o,h,l,c) in enumerate(bars):
        if side and t in rates:
            funding -= side * rates[t] * bars[i-1][4]
        if not side and i >= 56 and last is not None:
            prior = bars[i-56:i-1]
            price = bars[i-1][4]
            direction = int(price > max(b[2] for b in prior)) - int(price < min(b[3] for b in prior))
            distance = 2 * statistics.mean(max(bars[j][2],bars[j-1][4]) -
                                            min(bars[j][3],bars[j-1][4]) for j in range(i-20,i))
            if direction and direction*last <= .0005 and .0016*o < .1*distance:
                entry, side, start, funding = o, direction, t, 0.
                stop = o - side*distance
                risk = distance + .0016*o
        if t in rates:
            last = rates[t]
        if not side:
            continue
        hit = l <= stop if side == 1 else h >= stop
        if hit or i == len(bars)-1:
            exit_px = (min(o,stop) if side == 1 else max(o,stop)) if hit else c
            gross = side*(exit_px-entry)
            cost = .0008*(entry+exit_px)
            trades.append(dict(start=start,end=t,side=side,entry=entry,exit=exit_px,
                               forced=not hit,funding=funding,risk=risk,
                               net=(gross+funding-cost)/risk,stress=(gross+funding-2*cost)/risk))
            side = 0
        else:
            window = bars[i-19:i+1]
            stop = (max(stop,min(b[3] for b in window)) if side == 1
                    else min(stop,max(b[2] for b in window)))
    return trades


def run(key):
    symbol, year = key
    try:
        bars, rates, digest = load(symbol, year)
        trades = replay(bars, rates)
        vals = list(rates.values())
        carry = sum(statistics.mean(vals[i-21:i]) > .0002 and min(vals[i-3:i]) > 0
                    for i in range(21,len(vals)+1))
        for tr in trades:
            print('TRADE',symbol,year,json.dumps(tr))
        print('RESULT',symbol,year,len(bars),len(vals),carry,len(trades),
              sum(t['net'] for t in trades),sum(t['stress'] for t in trades),digest)
        return True
    except Exception as exc:
        print('BLOCKED',symbol,year,str(exc)[:180])
        return False


if __name__ == '__main__':
    with ThreadPoolExecutor(3) as pool:
        results = list(pool.map(run, [(s,y) for s in ('BTCUSDT','ETHUSDT','SOLUSDT')
                                      for y in (2024,2025,2026)]))
    if not all(results):
        raise SystemExit('Incomplete data')
