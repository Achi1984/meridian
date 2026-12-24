"""Independent raw-path verification #2372. Account selection and breach time are inputs."""
import csv
import gzip
import json
import math
from collections import Counter, defaultdict
from datetime import date, timedelta
from pathlib import Path

HERE = Path(__file__).resolve().parent
MODES = ('base', 'half', 'depth', 'funding', 'combined')
SCENARIOS = ('normal', 'double', 'delay', 'gap', 'extreme')


def reconstruct(bars, final, rates):
    prices = [v[0] for v in bars]+[final]
    limit = prices[0]*1.10
    stop = next((i for i, v in enumerate(bars, 1) if v[1]>=limit*(1-1e-13)), None)
    cutoff = stop or len(bars)
    squeeze = None
    for m in range(60, cutoff):
        if bars[m-1][3]/prices[m-60] >= 1.05:
            old = math.fsum(v[4] for v in bars[m-30:m-15])
            if old>0 and math.fsum(v[4] for v in bars[m-15:m]) >= 2*old:
                squeeze = m
                break
    previous = None
    payments = {}
    alarm = None
    for h, interval, rate, mark in rates:
        if h<0 or h*60>len(bars):
            continue
        if h==0 and previous is None:
            previous = 0
            continue
        if previous is None or interval not in (1,2,4,8) or h-previous!=interval or not mark or mark<=0:
            raise ValueError('funding gap')
        previous = h
        payments[h*60] = rate*mark
        if alarm is None and h*60+1<cutoff and math.fsum(payments.values())/prices[0]<=-.005:
            alarm = h*60+1
    if previous is None or previous*60!=len(bars):
        raise ValueError('missing final funding')
    return prices, stop, payments, squeeze, alarm


def verify(r, path, depth):
    prices, stop, payments, squeeze, alarm = path
    mode, scenario = r['mode'], r['scenario']
    amount, bp = float(r['amount']), int(r['bp'])
    if bp!=(10 if scenario=='normal' else 20) or not 0<amount<=100:
        raise ValueError('fee or size')
    if mode in ('depth','combined') and not (depth and math.isfinite(depth) and 5<=amount<=depth*.01+1e-7):
        raise ValueError('depth')
    t = len(prices)-1
    reason, price = 'time', prices[t]
    if stop is not None:
        reason, t = 'stop', stop
        price = max(1.1*prices[0], prices[t-1], prices[t])
        if scenario in ('delay','extreme'):
            t = min(t+5,len(prices)-1)
            price = max(price,prices[t])
        price *= {'gap':1.05, 'extreme':1.20}.get(scenario,1.)
    minute = int(r['minutes'])
    if r['reason'] in ('day','peak','liquidation') and 0<=minute<=t:
        if minute<t:
            price = prices[minute]
        reason, t = r['reason'], minute
    options = [squeeze if mode in ('half','combined') else None,
               alarm if mode in ('funding','combined') else None]
    part = min((m for m in options if m and m<=t), default=None)
    actual = float(r['partial']) if r['partial'] else None
    if (t,reason,part)!=(minute,r['reason'],actual):
        raise ValueError(('timing',t,reason,part,r))
    units = amount/prices[0]
    cost = units*price if not part else units*(price+prices[part])/2
    funding = units*math.fsum(x*(.5 if part and m>part else 1.) for m,x in payments.items() if m<=t)
    penalty = .005*units*price*(.5 if part else 1.) if reason=='liquidation' else 0.
    fees = (amount+cost)*bp/10000
    expected = dict(planned=amount*(.1+2.1*bp/10000),fees=fees,funding=funding,penalty=penalty,
                    net=amount-cost+funding-fees-penalty)
    for k,v in expected.items():
        if not math.isclose(float(r[k]),v,abs_tol=1e-7,rel_tol=0):
            raise ValueError((k,v,r))


def audit(root=HERE.parent, folder=HERE):
    grouped, counts, seen, days = defaultdict(list), Counter(), set(), set()
    with (folder/'fills.csv').open() as f:
        for r in csv.DictReader(f):
            key, book = (r['coin'],r['day']), (r['mode'],r['scenario'])
            d = date.fromisoformat(r['day'])
            end = d+timedelta(days=5)
            if (book,key) in seen or d<date(2021,12,1) or end>=date(2026,12,1):
                raise ValueError('duplicate or date')
            days.update([key,(r['coin'],str(end))])
            seen.add((book,key))
            counts[book]+=1
            grouped[key].append(r)
    if set(counts)!={(m,s) for m in MODES for s in SCENARIOS}:
        raise ValueError('book coverage')
    daily, extras = {}, {}
    for i in range(8):
        with (root/f'days{i}.csv').open() as f:
            for c,d,x,*_ in csv.reader(f):
                if (c,d) in days:
                    daily[c,d]=float(x)
        with (root/f'extra{i}.jsonl').open() as f:
            for c,d,_,_,depth,rates in map(json.loads,f):
                if (c,d) in grouped:
                    extras[c,d]=depth,rates
    for i in range(8):
        with gzip.open(root/'seven'/f'raw{i}.gz','rt') as f:
            for c,d,bars,_,_,err in map(json.loads,f):
                if (c,d) not in grouped:
                    continue
                if err or len(bars)!=7200 or bars[0][0]!=daily[c,d]:
                    raise ValueError(('path',c,d))
                depth,rates = extras[c,d]
                final = daily[c,str(date.fromisoformat(d)+timedelta(days=5))]
                path = reconstruct(bars,final,rates)
                for r in grouped.pop((c,d)):
                    verify(r,path,depth)
    if grouped:
        raise ValueError('missing raw bars')
    return counts


if __name__=='__main__':
    result=audit()
    print(len(result),'books',sum(result.values()),'fills independently verified')
