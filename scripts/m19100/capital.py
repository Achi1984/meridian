"""M19.108. Closed-equity sensitivity with reusable cash and ten-unit lots."""
import csv
import json
import math
import sys
from pathlib import Path
from datetime import datetime, timezone

import cadence
from history import RULES, M, guard, at, value


def quantity(cash, price, bp):
    if not cash > 0 or not price > 0:
        raise ValueError('cash or price')
    lots = math.floor(min(1000., cash)/(1+bp/10000)/price/10)
    if not lots:
        raise ValueError('below one lot')
    return 10*lots


def simulate(prepared, bp, scheduled):
    cash = peak = 1000.
    free = n = 0
    weeks = {}
    dd = 0.
    for t, price, exits in prepared:
        if t+5*M < free:
            continue
        free, unit = exits[scheduled, bp]
        pnl = quantity(cash, price, bp)*unit
        cash += pnl
        week = datetime.fromtimestamp(free/1000, timezone.utc).isocalendar()[:2]
        weeks[week] = weeks.get(week, 0.) + pnl
        peak = max(peak, cash)
        dd = max(dd, 1-cash/peak)
        n += 1
    remaining = sorted(weeks.values())[:-5]
    return dict(n=n, weeks=len(weeks),
                without_best5=round(math.fsum(remaining),6) if remaining else None,
                net=round(cash-1000,6), closed_dd_pct=round(100*dd,6))


def run(folder, ratesfile, paths):
    cadence.run(folder, ratesfile, paths)
    frozen = json.loads(Path(__file__).with_name('validation.json').read_text())
    rates = {int(t): v for t,v in json.loads(ratesfile.read_bytes())['rates'].items()}
    guard(max(rates))
    rows = list(csv.DictReader((folder/'signals.csv').read_text(encoding='utf-8-sig').splitlines()))
    signals = [int(r['signal']) for r in rows]
    results = {}
    for name,key in RULES.items():
        prepared = []
        for t, row in zip(signals, rows):
            guard(t+720*M)
            bars = json.loads((paths/f'{t}.json').read_bytes())
            h = 240 if name == 'Control' else int(row[key])
            _, lag = cadence.schedule(t,h,signals,[b['volume'] for b in bars[h:h+7]])
            if lag is None or at(bars,5) != 5:
                raise ValueError('unpriced trade')
            price = bars[5]['open']
            exits = {}
            for mode,j in [('initial', at(bars,h)), ('scheduled', h+lag)]:
                for bp in (7,14):
                    exits[mode,bp] = (t+j*M, value(t,bars,rates,5,j,price,bp))
            prepared.append((t,price,exits))
        results[name] = {}
        for period in ('all','2026'):
            items = [p for p in prepared if period == 'all' or
                     datetime.fromtimestamp(p[0]/1000, timezone.utc).year == 2026]
            results[name][period] = {str(bp): {mode:simulate(items,bp,mode)
                                      for mode in ('initial','scheduled')} for bp in (7,14)}
        check = results[name]['all']['7']['initial']
        if check['net'] != frozen[name]['lot_only_net'] or check['n'] != frozen[name]['completed']:
            raise ValueError('lot baseline mismatch')
    return results


if __name__ == '__main__':
    print(json.dumps(run(*map(Path,sys.argv[1:])), indent=2, allow_nan=False))
