"""Offline portfolio study #2267. Inputs from #2264 and FRED."""
import csv
import hashlib
import json
import math
import sys
import zipfile
from datetime import date, timedelta
from pathlib import Path

ASSETS = ('BTC-USD', 'ETH-USD', 'QQQ', 'GLD')
START = 10000.
DIGEST = '8349dd5a85b6064ebb87089501107ba6db44c118e0cd22f3f7ae1e56fdbaeef0'


def ladder(rows):
    level = 4
    prev = 0
    levels = {}
    for i, (day, op, close) in enumerate(rows):
        if i >= 201:
            avg = math.fsum(x[2] for x in rows[i-201:i-1])/200
            signal = rows[i-2][2]
            side = int(signal > 1.02*avg) - int(signal < .98*avg)
            if side and side == prev:
                level = min(4, max(1, level+side))
                prev = 0
            else:
                prev = side
        levels[day] = level/4
    return levels


def daily(day, rates, mult):
    lag = (day.replace(day=1)-timedelta(days=1)).replace(day=1)-timedelta(days=1)
    return max(0., rates[lag.isoformat()[:7]]-.5*mult)/36500


def execute(group, targets, opening, units, cash, fees):
    orders = {k: targets[k]-units[k]*opening[k] for k in group}
    proceeds = sum(-v*(1-fees[k]) for k,v in orders.items() if v < 0)
    need = sum(v*(1+fees[k]) for k,v in orders.items() if v > 0)
    scale = min(1., (cash+proceeds)/need) if need else 1.
    volume = cost = 0.
    for k in sorted(group, key=orders.get):
        v = orders[k]*scale if orders[k] > 0 else orders[k]
        units[k] += v/opening[k]
        volume += abs(v)
        cost += abs(v)*fees[k]
        cash -= v+abs(v)*fees[k]
        if cash < -1e-7 or units[k] < -1e-7:
            raise ArithmeticError('borrowing or short')
    return max(cash,0.), volume, cost, int(scale < 1.-1e-10)


def run(data, levels, rates, years, mode, mult, interest):
    shared = sorted(set.intersection(*(set(data[k]) for k in ASSETS)))
    days = [d for d in shared if years[0] <= int(d[:4]) <= years[1]]
    first, last = days[0], days[-1]
    sessions = set(days)
    fees = {k: mult*(.0025 if k in ASSETS[:2] else .001) for k in ASSETS}
    units = dict.fromkeys(ASSETS,0.)
    marks = dict.fromkeys(ASSETS,0.)
    cash = peak = START
    cost = volume = earned = dd = 0.
    cuts = 0
    month = None
    reserve, log = [], []
    day = date.fromisoformat(first)
    while day.isoformat() <= last:
        d = day.isoformat()
        if d != first and interest:
            accrual = cash*daily(day,rates,mult)
            cash += accrual
            earned += accrual
        if d in sessions and (d == first or (mode != 'hold' and d[:7] != month)):
            month = d[:7]
            nav = cash+sum(units[k]*marks[k] for k in ASSETS)
            weights = {k: .2*(levels[k][d] if mode == 'dynamic' else 1.) for k in ASSETS}
            targets = {k: nav*weights[k] for k in ASSETS}
            before = cost
            for group in (ASSETS[:2], ASSETS[2:]):
                opening = {k: data[k][d][0] for k in group}
                cash, vol, paid, cut = execute(group,targets,opening,units,cash,fees)
                volume += vol
                cost += paid
                cuts += cut
            log.append(dict(day=d,nav=nav,**weights,cash=cash,fees=cost-before))
        for k in ASSETS:
            if d in data[k]:
                marks[k] = data[k][d][1]
            elif k in ASSETS[:2]:
                raise ValueError('crypto gap')
        gross = sum(units[k]*marks[k] for k in ASSETS)
        liquidation = sum(units[k]*marks[k]*fees[k] for k in ASSETS)
        equity = gross+cash-liquidation
        reserve.append(cash/(gross+cash))
        peak = max(peak,equity)
        dd = max(dd,1-equity/peak)
        day += timedelta(days=1)
    return dict(first=first,last=last,net_usd=equity-START,return_pct=100*(equity/START-1),
                dd_pct=100*dd,cost=cost+liquidation,interest_usd=earned,
                cash_pct=100*math.fsum(reserve)/len(reserve),volume_usd=volume+gross,
                allocations=len(log),capped_groups=cuts), log


def write(path, rows):
    with open(path,'w',newline='') as stream:
        writer = csv.DictWriter(stream,fieldnames=rows[0],lineterminator='\n')
        writer.writeheader()
        for row in rows:
            writer.writerow({k:round(v,6) if isinstance(v,float) else v for k,v in row.items()})


def main(path):
    with zipfile.ZipFile(path) as z:
        raw = z.read('inputs.json')
    if hashlib.sha256(raw).hexdigest() != DIGEST:
        raise ValueError('wrong source')
    source = json.loads(raw)
    data = {k:{d:(op,c) for d,op,c in source[k]} for k in ASSETS}
    levels = {k:ladder(source[k]) for k in ASSETS}
    rates = json.loads(Path(__file__).with_name('rates.json').read_text())
    totals, events = [], []
    for years in ((2019,2021),(2022,2025)):
        for interest in (True,False):
            for mult in (1,2):
                for mode in ('hold','monthly','dynamic'):
                    key = dict(year=years[0],interest=interest,mult=mult,mode=mode)
                    stats, log = run(data,levels,rates,years,mode,mult,interest)
                    totals.append(dict(**key,**stats))
                    events.extend(dict(**key,**row) for row in log)
    write('results.csv',totals)
    write('allocations.csv',events)


if __name__ == '__main__':
    main(sys.argv[1])
