"""#2321. Frozen 96-hour ETH pair baskets. No account or network access."""
import csv
import gzip
import json
import math
import sys
from collections import defaultdict
from datetime import date, timedelta
from pathlib import Path

ETH = 'ETHUSDT'
BTC = 'BTCUSDT'
INPUT = Path('rotation_input.csv')


def read(path):
    with open(path) as src:
        return list(csv.DictReader(src))


def freeze(weekexit, pressure, btc):
    """Compress validated #2317 paths to the sufficient statistics for a fixed exit."""
    opens = {}
    with open(btc) as src:
        for day, value in csv.reader(src):
            opens[date.fromisoformat(day)] = float(value)
    prior = {(x['day'], x['coin']): float(x['weekend'])
             for x in read(pressure/'signals.csv') if x['coin'] in (BTC, ETH)}
    data = {}
    for i in range(4):
        with gzip.open(weekexit/f'weekexit{i}.gz', 'rt') as src:
            for day, coin, trades, marks, events, _ in map(json.loads, src):
                entry = trades[0][0]
                ratios = [v/entry for v in marks[1:97]]
                paid = [r*ratios[h-1] for h, _, r in events if 0 < h <= 96]
                # Absolute upper bound on hourly mark loss plus margin per unit.
                # Includes all possible funding debits and two-sided stressed fees.
                bound = max(abs(x-1)+.05*x+.002*(1+x) for x in ratios)+sum(map(abs, paid))
                data[day,coin] = (trades[96][0]/entry, sum(paid), bound)
    entries = defaultdict(list)
    for r in read(weekexit/'entries.csv'):
        if int(r['pair_eth']):
            entries[r['day']].append(r)
    with INPUT.open('w') as dst:
        out = csv.writer(dst, lineterminator='\n')
        out.writerow('day,coin,side,distance,exit_ratio,paid,bound,btc30,eth_minus_btc'.split(','))
        for day, rows in sorted(entries.items()):
            d = date.fromisoformat(day)
            trend = opens[d-timedelta(days=1)]/opens[d-timedelta(days=31)]-1
            strength = prior[day,ETH]-prior[day,BTC]
            out.writerow([day,ETH,'','',*data[day,ETH],trend,strength])
            for r in rows:
                out.writerow([day,r['coin'],r['pair_eth'],r['distance'],*data[day,r['coin']],'',''])


def account(groups, multiplier=1, skip=()):
    cash = peak = 1000.
    dd = 0.
    pnl = {}
    gross = costs = funding = 0.
    for day, legs in groups:
        if day in skip:
            continue
        alt = [int(x['side'])*min(1000,.9*cash,.01*cash/float(x['distance']))/6 for x in legs[1:]]
        pos = [-sum(alt), *alt]
        assert sum(abs(p)*float(x['bound']) for p,x in zip(pos,legs)) < cash
        profit = 0.
        for p, leg in zip(pos,legs):
            ratio = float(leg['exit_ratio'])
            move = p*(ratio-1)
            fee = abs(p)*(1+ratio)*.001*multiplier
            payment = p*float(leg['paid'])
            gross += move
            costs += fee
            funding += payment
            profit += move-fee-payment
        pnl[day] = profit
        cash += profit
        peak = max(peak,cash)
        dd = max(dd,1-cash/peak)
    assert math.isclose(cash-1000,gross-costs-funding,abs_tol=1e-8)
    return dict(net=cash-1000,dd_close_pct=100*dd,gross=gross,costs=costs,funding_paid=funding), pnl


def run():
    groups = defaultdict(list)
    for leg in read(INPUT):
        d = date.fromisoformat(leg['day'])
        assert d.weekday()==0 and '2021-12-01'<=leg['day']<'2026-11-27'
        groups[leg['day']].append(leg)
    assert all(legs[0]['coin']==ETH and len(legs)>=2 for legs in groups.values())
    # Comparators from #2317 results.csv, in order net, ex5, double, combined.
    checks = {'early': (48,23.72184155,-28.25517295,5.78531601,-43.17701195),
              'late': (45,62.79138986,12.19384887,51.08414578,2.65319334)}
    rows = []
    for block, expected in checks.items():
        base = [(day,legs) for day,legs in sorted(groups.items()) if
                (day<'2024-01-01')==(block=='early')]
        bull = [(d,l) for d,l in base if float(l[0]['btc30'])>.05]
        assert len(base)==expected[0] and len(bull)==18
        positive = [(d,l) for d,l in bull if float(l[0]['eth_minus_btc'])>0]
        other = [(d,l) for d,l in bull if float(l[0]['eth_minus_btc'])<=0]
        original = account(base)[1]
        for name, group in [('all',base),('bull',bull),('bull_eth_up',positive),('bull_other',other)]:
            row = dict(block=block, group=name, n=len(group),
                       historical_contribution=sum(original[d] for d,_ in group))
            for mult in (1,2):
                full, pnl = account(group,mult)
                if mult==1:
                    row.update(**full)
                else:
                    row['double'] = full['net']
                skip = sorted(pnl,key=pnl.get,reverse=True)[:5]
                row['ex5' if mult==1 else 'combined'] = (
                    account(group,mult,skip)[0]['net'] if len(group)>5 else None)
            if name=='all':
                for key, number in zip(('net','ex5','double','combined'),expected[1:]):
                    assert abs(row[key]-number)<1e-7
            rows.append(row)
    with open('rotation.csv','w') as dst:
        out = csv.DictWriter(dst,fieldnames=rows[0],lineterminator='\n')
        out.writeheader()
        for row in rows:
            out.writerow({k:round(v,8) if isinstance(v,float) else v for k,v in row.items()})


if __name__=='__main__':
    if len(sys.argv)>1:
        freeze(*map(Path,sys.argv[1:]))
    run()
