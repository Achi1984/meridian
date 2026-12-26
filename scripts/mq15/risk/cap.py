"""MQ14 offline only. See PLAN.md for the frozen exposure test."""
from collections import defaultdict
from datetime import datetime
from pathlib import Path
from statistics import median
from zoneinfo import ZoneInfo
import csv
import hashlib
import json
import math
import sys
import zipfile

HERE = Path(__file__).parent
PIN = '5dba9b5517ea388bb595a3708ed431cf150dafe72906ee36badc9065f68dcebe'
VIENNA = ZoneInfo('Europe/Vienna')
CUTOFF = int(datetime(2027, 1, 1, tzinfo=VIENNA).timestamp()*1000)
START = 1792627200000
STEP = 900000
MARKETS = ('ALGO','ENA','ETC','ICP','LTC')
HOLDS = (4,8,16,32)


def guard(*ts):
    if datetime.now(VIENNA).year >= 2027 or any(
        type(t) != int or not 0 <= t < CUTOFF for t in ts
    ):
        raise ValueError('invalid timestamp or locked period')


def load(path):
    guard()
    if hashlib.sha256(Path(path).read_bytes()).hexdigest() != PIN:
        raise ValueError('archive mismatch')
    prices, rates, signals = {}, {}, {}
    with zipfile.ZipFile(path) as f:
        for c in MARKETS:
            guard()
            d = json.loads(f.read('alt-results/'+c+'.json'))
            bars = d['bars']
            times = [x['time'] for x in bars]
            funding = {int(k):v for k,v in d['rates'].items()}
            guard(*times, *funding)
            if times != list(range(START,START+5760*STEP,STEP)) or set(funding) != set(times[::32]):
                raise ValueError('missing data')
            if not all(math.isfinite(b[k]) and b[k]>0 for b in bars for k in ('open','close','high')):
                raise ValueError('bad price')
            if not all(math.isfinite(v) for v in funding.values()):
                raise ValueError('bad funding')
            prices[c] = [x['open'] for x in bars]
            rates[c] = [funding.get(t,0) for t in times]
            signals[c] = {}
            prev, group = -100, 0
            for i in range(100,len(bars)):
                b = bars[i-1]
                if (b['high'] >= 1.02*bars[i-4]['open'] and b['close'] < b['open']
                    and b['close'] <= .995*b['high']
                    and b['volume'] >= 1.5*median(t['volume'] for t in bars[i-97:i-1])):
                    if i-prev >= 96:
                        group += 1
                    prev = i
                    signals[c][i] = group
    return prices, rates, signals


def allocate(wishes, used, mode):
    if mode not in ('full','cap','half'):
        raise ValueError('mode')
    total = defaultdict(float)
    for (_,coin), amount in wishes.items():
        total[coin] += amount
    result = {}
    for key, amount in wishes.items():
        c = key[1]
        free = max(0., 500-used.get(c,0))
        scale = .5 if mode=='half' else 1.
        if mode=='cap' and total[c]>free:
            scale = free/total[c]
        result[key] = amount*scale
    return result


def replay(data, coins, start, end, factor, mode):
    guard(START+start*STEP,START+(end-1)*STEP)
    prices, rates, signals = data
    fee = factor*.0007
    cash = {h:250. for h in HOLDS}
    opened, episodes = {}, defaultdict(float)
    peak = 1000.
    dd = peak_nominal = turnover = cost = funding = 0.
    forced = n = reduced = blocked = 0
    for i in range(start,end):
        used = defaultdict(float)
        for key in list(opened):
            h,c = key
            at, group, amount, qty, carry = opened[key]
            mark = qty*prices[c][i]
            paid = mark*rates[c][i]
            carry += paid
            cash[h] -= paid
            funding += paid
            if i>=at+h or i==end-1:
                forced += int(i<at+h)
                n += 1
                cash[h] += mark*(1-fee)
                turnover += mark
                cost += mark*fee
                episodes[c,group] += mark*(1-fee) - amount*(1+fee) - carry
                del opened[key]
            else:
                used[c] += amount
                opened[key] = at, group, amount, qty, carry
        now = [c for c in coins if i in signals[c]]
        if now and i<end-1:
            busy = {h for h,c in opened}
            wishes = {(h,c):min(250.,cash[h]/(1+fee))/len(now) for h in HOLDS
                      if h not in busy and cash[h]>0 for c in now}
            for key,amount in allocate(wishes,used,mode).items():
                h,c = key
                if amount<=1e-8:
                    blocked += 1
                    continue
                reduced += int(amount<wishes[key]-1e-8)
                cash[h] -= amount*(1+fee)
                turnover += amount
                cost += amount*fee
                used[c] += amount
                opened[key] = i, signals[c][i], amount, amount/prices[c][i], 0.
        peak_nominal = max(peak_nominal,max(used.values(),default=0))
        if mode=='cap' and peak_nominal>500.000001:
            raise ValueError('cap exceeded')
        nav = sum(cash.values())+sum(t[3]*prices[c][i]*(1-fee) for (_,c),t in opened.items())
        if nav<=0 or not math.isfinite(nav):
            raise ValueError('nonpositive equity')
        peak = max(peak,nav)
        dd = max(dd,1-nav/peak)
    net = sum(cash.values()) - 1000
    if opened or abs(net-sum(episodes.values()))>1e-7 or abs(turnover*fee-cost)>1e-7:
        raise ValueError('ledger mismatch')
    return dict(cost_factor=factor,mode=mode,n=n,forced=forced,reduced=reduced,blocked=blocked,
                peak_asset=peak_nominal,turnover=turnover,cost=cost,funding_paid=funding,
                net=net,dd_pct=100*dd,episodes=len(episodes),
                ex_episode=net-max([0.,*episodes.values()]))


def main(path):
    data = load(path)
    rows = []
    for period,a,b in [('A',100,4032),('B',4032,5760)]:
        for universe,coins in [('ALGO',('ALGO',)),('five',MARKETS)]:
            for factor in [1,2]:
                for mode in ('full','cap','half'):
                    row = replay(data,coins,a,b,factor,mode)
                    rows.append(dict(period=period,universe=universe,**{
                        k:round(v,6) if isinstance(v,float) else v for k,v in row.items()}))
    with (HERE/'results.csv').open('w',newline='') as f:
        writer = csv.DictWriter(f, fieldnames=rows[0],lineterminator='\n')
        writer.writeheader()
        writer.writerows(rows)


if __name__=='__main__':
    main(sys.argv[1])
