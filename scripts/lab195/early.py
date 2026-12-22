"""V12.192–195. Closed-bar historical research, no account connection."""
from bisect import bisect_left
from math import fsum
from pathlib import Path
from statistics import median
import json
import os
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'lab190'))
from compare import year_loader, history, BAR, DAY, COINS
from replay import exit_fill, NOTIONAL

FEE = .0008


def signal(past):
    b = past[-1]
    if b['volume'] < 2*median(x['volume'] for x in past[:-1]):
        return None
    hi = max(x['high'] for x in past[-25:-1])
    lo = min(x['low'] for x in past[-25:-1])
    if b['high'] <= hi and b['low'] >= lo and b['close'] >= (hi+lo)/2:
        return hi
    return None


def confirm(flow, last_rate):
    return (flow['buy_share'] is not None and flow['buy_share'] >= .55
            and flow['oi_change'] is not None and flow['oi_change'] > 0
            and last_rate <= .0001)


def long_trade(bars, rates, trailing):
    entry = bars[0]['open']
    qty = NOTIONAL / entry
    stop = entry*.985
    funding = 0.
    active = False
    reason = 'time'
    for i,b in enumerate(bars):
        if i:
            funding -= qty*b['open']*rates.get(b['time'],0.)
        px = exit_fill(1,stop,b)
        if px is not None:
            reason = 'trail' if active else 'stop'
            break
        # A high first modifies the following bar's stop.
        if trailing and b['high'] >= entry*1.015:
            stop = max(stop,entry,b['high']*.9925)
            active = True
    else:
        px = bars[-1]['close']
    gross = qty*(px-entry)
    cost = FEE*qty*(entry+px)
    return dict(entry=entry,exit=px,end=b['time'],reason=reason,
                gross=gross,cost=cost,funding=funding,net=gross+funding-cost)


def evaluate(coin, bars, rates, flow, start, end):
    stamps = sorted(rates)
    i = (start-bars[0]['time'])//BAR
    if i < 97 or [b['time'] for b in bars[i-97:]] != list(range(start-97*BAR,end,BAR)):
        raise ValueError('incomplete panel')
    slots = []
    for t in range(start,end-15*BAR,BAR):
        if slots and t < slots[-1]['at'] + 16*BAR:
            continue
        j = i+(t-start)//BAR
        level = signal(bars[j-97:j])
        if level is None:
            continue
        idx = bisect_left(stamps,t)-1
        if idx < 0 or t-stamps[idx] > 8*3600000:
            raise ValueError('no prior funding')
        f = flow[t]
        rate = rates[stamps[idx]]
        future = bars[j:j+16]
        trades = {'volume':long_trade(future,rates,False)}
        if confirm(f,rate):
            trades['flow'] = trades['volume']
            trades['trail'] = long_trade(future,rates,True)
        slots.append(dict(coin=coin,at=t,threshold=level,prior_rate=rate,
                          rate_time=stamps[idx],flow=f,trades=trades,
                          gap_above=future[0]['open']>level,
                          breakout=any(b['high']>level for b in future)))
    return slots


def summary(slots, mode):
    chosen = [s for s in slots if mode in s['trades']]
    trades = [s['trades'][mode] for s in chosen]
    sums = {k:fsum(t[k] for t in trades) for k in ('gross','net','cost','funding')}
    best = sorted([t['net'] for t in trades if t['net']>0],reverse=True)[:3]
    return dict(**sums,count=len(trades),stress=sums['net']-sums['cost'],
                without3=sums['net']-fsum(best),
                breakouts=sum(s['breakout'] for s in chosen),
                gaps=sum(s['gap_above'] for s in chosen),
                trailing_exits=sum(t['reason']=='trail' for t in trades),
                missing_oi=sum(s['flow']['oi_change'] is None for s in chosen),
                by_coin={c:fsum(s['trades'][mode]['net'] for s in chosen if s['coin']==c)
                         for c in COINS})


def main(panel):
    end = history.END - (365*DAY if panel=='older' else 0)
    start = end-365*DAY
    loader = year_loader(end)
    sources,slots = {},[]
    for coin in COINS:
        bars,rates,flow,sources[coin] = loader.load(coin)
        if not sources[coin]['coverage']['oi_change']:
            raise ValueError('missing OI panel')
        slots.extend(evaluate(coin,bars,rates,flow,start,end))
    totals = {k:summary(slots,k) for k in ('volume','flow','trail')}
    for k,v in totals.items():
        print(k,json.dumps(v))
    result = dict(start=start,end=end,commit=os.environ['GITHUB_SHA'],
                  sources=sources,slots=slots,summary=totals)
    Path(panel+'.json').write_text(json.dumps(result,allow_nan=False))


if __name__ == '__main__':
    main(sys.argv[1])
