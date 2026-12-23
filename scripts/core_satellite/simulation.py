"""Offline portfolio study #2269. Inputs from #2264 and FRED."""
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


def weights(mode, levels, d):
    if mode in ('hold','monthly'):
        return dict(zip(ASSETS, (1/3,1/3,1/3,0)))
    if mode not in ('cash','gold'):
        raise ValueError(mode)
    w = {k:.2+.4*levels[k][d]/3 for k in ASSETS[:3]}
    w['GLD'] = max(0.,1-sum(w.values())) if mode == 'gold' else 0.
    return w


def budget(w, nav, fees):
    factor = nav/(1+sum(w[k]*fees[k] for k in ASSETS))
    return {k:w[k]*factor for k in ASSETS}


def simulate(data, levels, rates, bounds, mode, mult, fixed=None):
    first,last = bounds
    fees = {k: mult*(.0025 if k in ASSETS[:2] else .001) for k in ASSETS}
    units = dict.fromkeys(ASSETS,0.)
    marks = dict.fromkeys(ASSETS,0.)
    cash = peak = START
    cost = volume = earned = dd = 0.
    month = None
    history, log, curve = [], [], []
    deposit = START
    day = date.fromisoformat(first)
    while day.isoformat() <= last:
        d = day.isoformat()
        if d != first:
            deposit *= 1+daily(day,rates,mult)
            accrual = cash*daily(day,rates,mult)
            cash += accrual
            earned += accrual
        shared = all(d in data[k] for k in ASSETS)
        if shared and (d == first or (fixed is None and mode != 'hold' and d[:7] != month)):
            month = d[:7]
            nav = cash+sum(units[k]*marks[k] for k in ASSETS)
            targets = fixed if fixed is not None else budget(weights(mode,levels,d),nav,fees)
            if fixed is not None and sum(fixed[k]*(1+fees[k]) for k in ASSETS)>START+1e-8:
                return None
            before = cost
            cuts = []
            for group in (ASSETS[:2], ASSETS[2:]):
                opening = {k:data[k][d][0] for k in group}
                cash, vol, paid, cut = execute(group,targets,opening,units,cash,fees)
                volume += vol
                cost += paid
                cuts.append(cut)
            actual = {k:units[k]*data[k][d][0] for k in ASSETS}
            shortfall = sum(max(0.,targets[k]-actual[k]) for k in ASSETS)
            log.append(dict(day=d,nav=nav,**actual,cash=cash,fees=cost-before,
                            crypto_cut=cuts[0],etf_cut=cuts[1],unfilled_usd=shortfall))
        for k in ASSETS:
            if d in data[k]:
                marks[k] = data[k][d][1]
            elif k in ASSETS[:2] or d == first:
                raise ValueError('missing quote')
        held = {k:units[k]*marks[k] for k in ASSETS}
        history.append((marks.copy(),held))
        gross = sum(held.values())
        liquidation = sum(held[k]*fees[k] for k in ASSETS)
        equity = gross+cash-liquidation
        curve.append((equity, deposit))
        peak = max(peak,equity)
        dd = max(dd,1-equity/peak)
        day += timedelta(days=1)
    means = [{k:math.fsum(h[i][k] for h in history)/len(history) for k in ASSETS}
             for i in range(2)]
    stats = dict(net_usd=equity-START,return_pct=100*(equity/START-1),dd_pct=100*dd,
                 cost=cost+liquidation,interest_usd=earned,avg_usd=sum(means[1].values()),
                 volume_usd=volume+gross,allocations=len(log),
                 **{k:sum(r[k] for r in log) for k in ('crypto_cut','etf_cut','unfilled_usd')})
    return stats,log,means,curve


def match(data, first, active, hold, by_asset):
    stats,_,(prices,amounts),_ = active
    if by_asset:
        return {k:amounts[k]/prices[k]*data[k][first][0] for k in ASSETS}
    scale = stats['avg_usd']/hold[0]['avg_usd']
    return {k:scale*hold[1][0][k] for k in ASSETS}

def write(path, rows):
    with open(path,'w',newline='') as stream:
        writer = csv.DictWriter(stream,fieldnames=rows[0],lineterminator='\n')
        writer.writeheader()
        for row in rows:
            writer.writerow({k:round(v,6) if isinstance(v,float) else v for k,v in row.items()})


def normalize(active, hold, bounds, mult, mode):
    # Ex-post only. Mix the existing equity path with a separate USD deposit.
    scale = hold[0]['avg_usd']/active[0]['avg_usd']
    if not 0 < scale < 1:
        raise ValueError('not a downscale')
    peak,dd = START,0.
    for value,deposit in active[3]:
        equity = scale*value+(1-scale)*deposit
        peak = max(peak,equity)
        dd = max(dd,1-equity/peak)
    return dict(first=bounds[0],last=bounds[1],mult=mult,mode=mode,scale=scale,
                avg_usd=scale*active[0]['avg_usd'],net_usd=equity-START,
                return_pct=100*(equity/START-1),dd_pct=100*dd,
                hold_net_usd=hold[0]['net_usd'],hold_dd_pct=hold[0]['dd_pct'])


def main(path):
    with zipfile.ZipFile(path) as z:
        raw = z.read('inputs.json')
    if hashlib.sha256(raw).hexdigest() != DIGEST:
        raise ValueError('wrong source')
    source = json.loads(raw)
    data = {k:{d:(op,c) for d,op,c in source[k]} for k in ASSETS}
    levels = {k:ladder(source[k]) for k in ASSETS}
    rates = json.loads(Path(__file__).with_name('rates.json').read_text())
    totals, events, supplemental = [], [], []
    for bounds in [('2019-01-02','2021-12-31'),('2022-01-03','2025-12-31')]:
        for mult in (1,2):
            def calc(mode, fixed=None):
                return simulate(data,levels,rates,bounds,mode,mult,fixed)
            cases = {m:calc(m) for m in ('hold','monthly','cash','gold')}
            required = {}
            for defense in ('cash','gold'):
                for prefix in ('passive','assets'):
                    mode = prefix+'_'+defense
                    fixed = match(data,bounds[0],cases[defense],cases['hold'],prefix=='assets')
                    required[mode] = sum(v*(1+mult*(.0025 if k in ASSETS[:2] else .001))
                                         for k,v in fixed.items())
                    result = calc(mode,fixed)
                    if result is None and prefix == 'passive':
                        supplemental.append(normalize(cases[defense],cases['hold'],bounds,mult,defense))
                    if result and abs(result[0]['avg_usd']-cases[defense][0]['avg_usd'])>1e-6:
                        raise ArithmeticError('investment mismatch')
                    cases[mode] = result
            for mode,result in cases.items():
                key = dict(first=bounds[0],last=bounds[1],mult=mult,mode=mode)
                key['required_usd'] = required.get(mode,START)
                if result is None:
                    totals.append(dict(**key,status='requires_credit'))
                else:
                    stats,log,_,_ = result
                    totals.append(dict(**key,status='ok',**stats))
                    events.extend(dict(**key,**row) for row in log)
    write('supplement.csv',supplemental)
    write('results.csv',totals)
    write('allocations.csv',events)


if __name__ == '__main__':
    main(sys.argv[1])
