"""Offline stock overlay #2276. Historical comparisons only."""
from bisect import bisect_left
import csv
from datetime import date
import hashlib
import json
import math
import sys
import zipfile

DIGEST = '8349dd5a85b6064ebb87089501107ba6db44c118e0cd22f3f7ae1e56fdbaeef0'
START = 10000.
WINDOWS = ((2019, 2021), (2022, 2025))
COSTS_BP = {'maker':12, 'taker':25, 'stress':50}


def validate(rows, continuous=False):
    prev = None
    for d, op, close in rows:
        day = date.fromisoformat(d)
        if prev and (day <= prev or (continuous and (day-prev).days != 1)):
            raise ValueError('bad calendar')
        if not (math.isfinite(op) and math.isfinite(close) and min(op,close)>0):
            raise ValueError('invalid price')
        prev = day


def sma(rows, i):
    return math.fsum(b[2] for b in rows[i-199:i+1])/200


def targets(rows, rule):
    if rule not in ('dynamic','steps'):
        raise ValueError('unknown rule')
    prior, weight = 0, 1.
    result = [weight]*len(rows)
    for t in range(199, len(rows)-2):
        average = sma(rows,t)
        close = rows[t][2]
        side = -1 if close < .98*average else 1 if close > 1.02*average else 0
        if side and side == prior:
            if rule == 'dynamic':
                weight = .25 if side < 0 else 1.
            else:
                weight = min(1.,max(.25,weight+.25*side))
            prior = 0
        else:
            prior = side
        result[t+2] = weight
    return result


def signals(spy, qqq):
    dates = [x[0] for x in spy]
    if dates != [x[0] for x in qqq]:
        raise ValueError('mismatched US sessions')
    flags = [spy[i][2] < sma(spy,i) and qqq[i][2] < sma(qqq,i)
             for i in range(199,len(spy))]
    return dates[199:], flags


def previous(market, d):
    dates, flags = market
    idx = bisect_left(dates,d)-1
    if idx < 0:
        raise ValueError('missing stock warmup')
    return flags[idx]


def simulate(rows, weights, fee):
    cash = peak = START
    units = turnover = dd = 0.
    last = None
    changes = 0
    for (_,op,close),target in zip(rows,weights,strict=True):
        if target != last:
            amount = units*op
            gap = (amount+cash)*target-amount
            trade = gap/(1+math.copysign(fee*target,gap))
            cash -= trade+abs(trade)*fee
            units += trade/op
            if cash < -1e-7 or units < -1e-7:
                raise ArithmeticError('negative balance')
            turnover += abs(trade)
            changes += int(last is not None)
            last = target
        nav = cash+units*close*(1-fee)
        peak = max(peak,nav)
        dd = max(dd,100*(1-nav/peak))
    turnover += units*close
    return dict(net=nav-START, net_pct=100*(nav/START-1), dd_pct=dd,
                cost=turnover*fee, changes=changes)


def study(data):
    for k in ('BTC-USD','ETH-USD','SPY','QQQ'):
        validate(data[k],k.endswith('-USD'))
    market = signals(data['SPY'],data['QQQ'])
    output = []
    for symbol in ('BTC-USD','ETH-USD'):
        rows = data[symbol]
        dates = [b[0] for b in rows]
        for rule in ('dynamic','steps'):
            original = targets(rows,rule)
            cases = []
            for start,end in WINDOWS:
                i,j = dates.index(f'{start}-01-01'),dates.index(f'{end}-12-31')+1
                if i < 202:
                    raise ValueError('missing crypto warmup')
                panel = rows[i:j]
                flags = [previous(market,d) for d in dates[i:j]]
                base = original[i:j]
                reduced = [w/2 if flag else w for w,flag in zip(base,flags)]
                for scenario,bp in COSTS_BP.items():
                    a = simulate(panel,base,bp/10000)
                    b = simulate(panel,reduced,bp/10000)
                    cases.append(dict(symbol=symbol, rule=rule, start=start,end=end,
                                      scenario=scenario, bp=bp, days=len(panel),cut_days=sum(flags),
                                      **{'base_'+k:v for k,v in a.items()},
                                      **{'filter_'+k:v for k,v in b.items()},
                                      delta_usd=b['net']-a['net'],delta_dd_pp=b['dd_pct']-a['dd_pct'],
                                      passes_case=b['net']>max(0.,a['net']) and b['dd_pct']<a['dd_pct']))
            passes = all(r['passes_case'] for r in cases)
            output.extend(dict(**r,passes_all=passes) for r in cases)
    return output


if __name__ == '__main__':
    with zipfile.ZipFile(sys.argv[1]) as archive:
        raw = archive.read('inputs.json')
    if hashlib.sha256(raw).hexdigest()!=DIGEST:
        raise ValueError('mismatched input')
    rows = study(json.loads(raw))
    with open('filter.csv','w',newline='') as f:
        writer = csv.DictWriter(f,fieldnames=rows[0],lineterminator='\n')
        writer.writeheader()
        for row in rows:
            writer.writerow({k:(round(v,6) or 0.) if isinstance(v,float) else v for k,v in row.items()})
