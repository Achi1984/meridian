"""Historical portfolio comparison #2271."""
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


def budget(w, nav, fees):
    factor = nav/(1+sum(w[k]*fees[k] for k in ASSETS))
    return {k:w[k]*factor for k in ASSETS}


MODES = ('hold','monthly','reference','dynamic_cash','dynamic_gold','dynamic_mix',
         'core_cash','core_gold','core_mix')


def weights(mode, levels, d, first):
    if d == first or mode in ('hold','monthly'):
        return dict(zip(ASSETS,(1/3,1/3,1/3,0.)))
    if mode == 'reference':
        return {k:.2*levels[k][d] for k in ASSETS}
    kind, defense = mode.split('_')
    core = {'core':.6,'dynamic':0.}[kind]
    w = {k:(core+(1-core)*levels[k][d])/3 for k in ASSETS[:3]}
    w['GLD'] = max(0.,1-sum(w.values()))*{'gold':1.,'cash':0.,'mix':.5}[defense]
    return w


def orders(targets, opening, units):
    held = {k:units[k]*opening[k] for k in ASSETS}
    return ({k:min(held[k],targets[k]) for k in ASSETS},
            {k:max(targets[k]-held[k],0.) for k in ASSETS})


def buy(pending, opening, units, cash, fees):
    need = sum(pending[k]*(1+fees[k]) for k in ASSETS)
    scale = min(1.,cash/need) if need else 1.
    for k in ASSETS:
        units[k] += scale*pending[k]/opening[k]
    volume = scale*sum(pending.values())
    cost = sum(scale*pending[k]*fees[k] for k in ASSETS)
    return max(0.,cash-scale*need),volume,cost,int(scale<1.-1e-10)


def run(data, levels, rates, bounds, mode, mult, sync):
    first,last = bounds
    fees = {k:mult*(.0025 if k in ASSETS[:2] else .001) for k in ASSETS}
    units = dict.fromkeys(ASSETS,0.)
    marks = dict.fromkeys(ASSETS,0.)
    cash = peak = START
    cost = turnover = earned = dd = 0.
    cuts = sessions = days = 0
    month = pending = None
    day = date.fromisoformat(first)
    while day.isoformat() <= last:
        d = day.isoformat()
        days += 1
        if d != first:
            accrual = cash*daily(day,rates,mult)
            cash += accrual
            earned += accrual
        shared = all(d in data[k] for k in ASSETS)
        if shared and pending is not None:
            op = {k:data[k][d][0] for k in ASSETS}
            cash,vol,paid,cut = buy(pending,op,units,cash,fees)
            cost += paid
            turnover += vol
            cuts += cut
            pending = None
        if shared and (d == first or (mode!='hold' and d[:7]!=month)):
            month = d[:7]
            sessions += 1
            nav = cash+sum(units[k]*marks[k] for k in ASSETS)
            targets = budget(weights(mode,levels,d,first),nav,fees)
            op = {k:data[k][d][0] for k in ASSETS}
            if sync and d != first:
                targets,pending = orders(targets,op,units)
            clipped = False
            for group in (ASSETS[:2],ASSETS[2:]):
                cash,vol,paid,cut = execute(group,targets,op,units,cash,fees)
                turnover += vol
                cost += paid
                clipped |= bool(cut)
            cuts += int(clipped)
        for k in ASSETS:
            if d in data[k]:
                marks[k] = data[k][d][1]
            elif k in ASSETS[:2] or d == first:
                raise ValueError('missing quote')
        gross = sum(units[k]*marks[k] for k in ASSETS)
        liquidation = sum(units[k]*marks[k]*fees[k] for k in ASSETS)
        equity = gross+cash-liquidation
        peak = max(peak,equity)
        dd = max(dd,1-equity/peak)
        day += timedelta(days=1)
    if pending is not None:
        raise ValueError('unfinished order')
    cagr = (equity/START)**(365.25/days)-1
    return dict(net=equity-START,net_pct=100*(equity/START-1),dd_pct=100*dd,
                cagr_pct=cagr*100,calmar=cagr/dd if dd else None,cost=cost+liquidation,
                interest=earned,volume=turnover+gross,cut_months=cuts,dates=sessions)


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
    rows = []
    for bounds in [('2019-01-02','2021-12-31'),('2022-01-03','2025-12-31')]:
        for mult in (1,2):
            for mode in MODES:
                for sync in (False,True):
                    stats = run(data,levels,rates,bounds,mode,mult,sync)
                    rows.append(dict(year=bounds[0][:4],mult=mult,mode=mode,sync=sync,**stats))
    write('portfolios.csv',rows)


if __name__ == '__main__':
    main(sys.argv[1])
