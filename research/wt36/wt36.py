"""WT36 · offline, Python 3.10+. Run with python wt36.py data."""
import csv
import hashlib
import json
import sys
from pathlib import Path
from datetime import datetime, timedelta, timezone
from statistics import median
from math import isfinite

COINS = ('HYPE', 'SOL', 'SUI')
START = datetime(2026, 10, 2, tzinfo=timezone.utc)
STEP = timedelta(minutes=15)
N = 90 * 96


def load(folder, symbol):
    rows = {}
    for p in sorted(Path(folder).glob(symbol+'*.json')):
        for bar in json.loads(p.read_text()):
            t = datetime.fromisoformat(bar['t'].replace('Z', '+00:00'))
            values = tuple(float(bar[k]) for k in 'ohlcv')
            o,h,l,c,v = values
            if (not all(map(isfinite, values)) or not 0 < l <= min(o,c)
                    or max(o,c) > h or v < 0 or rows.setdefault(t, values) != values):
                raise ValueError((symbol,t))
    series = [rows[START+i*STEP] for i in range(-21,N)]
    print(symbol, hashlib.sha256(json.dumps(series).encode()).hexdigest())
    return series


def pick(data, i):
    # i is the entry bar, unseen when selecting.
    btc = data['BTC'][i-1][3] - data['BTC'][i-5][3]
    eligible = []
    for s in COINS:
        bars = data[s]
        base = (bars[i-2][4] + bars[i-3][4])/2
        close,vol = bars[i-1][3:]
        if base <= 0 or vol < 2.5*base:
            continue
        history = bars[i-21:i-1]
        if btc > 0 and close > max(b[1] for b in history):
            eligible.append((-vol/base,s,1))
        if btc < 0 and close < min(b[2] for b in history):
            eligible.append((-vol/base,s,-1))
    return min(eligible) if eligible else None


def fill(bar, entry, direction, last):
    o,h,l,c,_ = bar
    adverse,good = (l,h) if direction == 1 else (h,l)
    stop = entry*(1-direction*.015)
    target = entry*(1+direction*.025)
    if direction*(o-stop) <= 0:
        return o,'gap'
    if direction*(o-target) >= 0:
        return target,'tp'
    if direction*(adverse-stop) <= 0:
        return stop,'sl'
    if direction*(good-target) >= 0:
        return target,'tp'
    if last:
        return c,'end'


def simulate(data, signals, start, end):
    position = None
    for i in range(start,end):
        if not position and signals[i]:
            _,s,d = signals[i]
            position = (i,s,d,data[s][i][0])
        if position:
            j,s,d,p = position
            hit = fill(data[s][i],p,d,i == end-1)
            if hit:
                q,reason = hit
                yield j,i,s,d,p,q,reason
                position = None


def account(trades, leverage, cost):
    equity = peak = 150.
    dd = 0.
    wins = 0
    for _,_,_,d,p,q,_ in trades:
        r = leverage*(d*(q/p-1)-cost*(1+q/p))
        wins += r > 0
        equity *= max(0,1+r)
        peak = max(peak,equity)
        dd = max(dd,1-equity/peak)
        if not equity:
            break
    return equity,dd,wins


def run(data):
    signals = {i:pick(data,i) for i in range(21,N+21)}
    blocks = [list(simulate(data,signals,i,i+144)) for i in range(21,N+21,144)]
    continuous = list(simulate(data,signals,21,N+21))
    with open('trades.csv','w',newline='') as f:
        out = csv.writer(f,lineterminator='\n')
        out.writerow(['run','entry_utc','exit_bar_utc','symbol','side','entry','exit','reason'])
        for k,group in enumerate([continuous]+blocks):
            for j,i,*rest in group:
                out.writerow([k,START+(j-21)*STEP,START+(i-21)*STEP,*rest])
    print('continuous',len(continuous),'blocks',sum(map(len,blocks)), 'max trades',max(map(len,blocks)))
    for lev,cost in [(20,0),(20,.0007),(.01/.015,.0007)]:
        results = [account(b,lev,cost)[0] for b in blocks]
        print(lev,cost,'continuous balance/dd/wins',account(continuous,lev,cost),
              'blocks min/median/max/profitable/target',min(results),median(results),
              max(results),sum(x>150 for x in results),sum(x>=4560 for x in results))


if __name__ == '__main__':
    run({s:load(sys.argv[1],s) for s in (*COINS,'BTC')})
