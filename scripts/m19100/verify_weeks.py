"""Independent Decimal ledger for M19.110–115, 2026 UTC, 14 bp per side."""
import csv
import json
from collections import defaultdict
from datetime import datetime, timezone
from decimal import Decimal as D
from pathlib import Path
import sys
import time

MIN = 60000
LOCK = 1798758000000
FEE = D("0.0014")


def guard(ts=0):
    if max(ts, time.time_ns()//1000000) >= LOCK:
        raise ValueError("2027 locked")


def load(path):
    guard()
    return json.loads(path.read_bytes(), parse_float=D, parse_int=D)


def simulate(signals, rates, bars, key, mode, cap):
    cash = D(cap)
    free, last = 0, 0
    trades = []
    for t, row in signals.items():
        if t not in bars or t+5*MIN < free:
            continue
        b = bars[t]
        if b[5]['volume'] <= 0:
            raise ValueError("missing entry")
        ask = b[5]['open']
        size = min(cash, D(cap))
        if mode == 'range':
            spread = max(r['high'] for r in b[:5])/min(r['low'] for r in b[:5])-1
            if spread > D("0.02"):
                size *= D("0.02")/spread
        if mode == 'loss' and last < 0:
            size /= 2
        qty = (size // (ask*(1+FEE)*10))*10
        if qty <= 0:
            raise ValueError("insufficient funds")
        h = int(row[key])
        start = 5 if t+h*MIN in signals else 1
        end = next(i for i in range(h+start,h+7) if b[i]['volume']>0)
        free = t+end*MIN
        guard(free)
        cost = sum(rates[t+i*MIN]*b[i]['open'] for i in range(6,end+1)
                   if (t//MIN+i)%480 == 0)
        last = qty*(b[end]['open']*(1-FEE)-ask*(1+FEE)-cost)
        cash += last
        trades.append((free, last))
    return trades


def summary(trades):
    weeks = defaultdict(D)
    for ts, pnl in trades:
        weeks[datetime.fromtimestamp(ts/1000,timezone.utc).strftime('%G-W%V')] += pnl
    values = sorted(weeks.values())
    return dict(n=len(trades), net=round(float(sum(values)),6),
                own=round(float(sum(values[:-5])),6) if len(values)>5 else None,
                top=sorted(weeks, key=lambda w: (-weeks[w],w))[:5])


def run(folder, ratesfile, paths):
    guard()
    rows = list(csv.DictReader((folder/'signals.csv').read_text(encoding="utf-8-sig").splitlines()))
    signals = {int(r['signal']):r for r in rows}
    if list(signals) != sorted(signals) or len(signals) != len(rows):
        raise ValueError("invalid signal grid")
    rates = {int(k):v for k,v in load(ratesfile)['rates'].items()}
    guard(max(rates))
    bars = {}
    for ts in signals:
        guard(ts+720*MIN)
        if datetime.fromtimestamp(ts/1000,timezone.utc).year == 2026:
            bars[ts] = load(paths/f"{ts}.json")
            if [x['time'] for x in bars[ts]] != [ts+i*MIN for i in range(721)]:
                raise ValueError("time series")
    mix = []
    result = {}
    for key in ('oi','price_exit'):
        for mode in ('base','range','loss'):
            result[key+'_'+mode] = summary(simulate(signals,rates,bars,key,mode,1000))
        mix.extend(simulate(signals,rates,bars,key,'base',500))
    result['mix'] = summary(mix)
    return result


if __name__ == '__main__':
    print(json.dumps(run(*map(Path,sys.argv[1:])), indent=2))
