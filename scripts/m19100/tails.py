"""M19.104. Fixed-cohort exit delays, with the original M19.98 inputs."""
import csv
from datetime import datetime, timezone
import json
from math import ceil, fsum, isclose
from pathlib import Path
import sys

import history


def stats(values):
    ordered = sorted(values)
    n = len(ordered)
    return dict(n=n, delta=round(fsum(values), 6),
                worse=sum(v < -1e-8 for v in values),
                p10=round(ordered[ceil(n/10)-1], 6),
                worst5=round(fsum(ordered[:5]), 6),
                best5=round(fsum(ordered[-5:]), 6),
                trimmed=round(fsum(ordered[5:-5]), 6) if n > 10 else None)


def run(folder, ratesfile, paths):
    baseline = json.loads(Path(__file__).with_name('baseline.json').read_text())
    if history.run(folder, ratesfile, paths) != baseline:
        raise ValueError('input or result mismatch')
    rates = {int(t): r for t,r in json.loads(ratesfile.read_bytes())['rates'].items()}
    history.guard(max(rates))
    rows = list(csv.DictReader((folder/'signals.csv').read_text(encoding='utf-8-sig').splitlines()))
    results = {}
    for name,key in history.RULES.items():
        free, cash = 0, 1000.
        samples = []
        for row in rows:
            t = int(row['signal'])
            history.guard(t+720*history.M)
            if t + 5*history.M < free:
                continue
            bars = json.loads((paths/f'{t}.json').read_bytes())
            due = 240 if name == 'Control' else int(row[key])
            j = history.at(bars, due)
            size = min(cash, 1000.)
            pnl = history.value(t, bars, rates, 5, j, size, 7)
            changes = {}
            for lag in (1, 2, 5):
                end = history.at(bars, due+lag)
                changes[lag] = history.value(t, bars, rates, 5, end, size, 7) - pnl
            samples.append((datetime.fromtimestamp(t/1000, timezone.utc).year, changes))
            free = t + j*history.M
            cash += pnl
        ref = baseline['accounts'][name]
        if len(samples) != ref['per_side_bp']['7']['trades']:
            raise ValueError('cohort')
        results[name] = {period: {str(lag): stats([s[lag] for y,s in samples
                         if period == 'all' or y == 2026]) for lag in (1,2,5)}
                         for period in ('all','2026')}
        for lag, item in results[name]['all'].items():
            old = ref['fixed_cohort'][f'exit_plus_{lag}m']
            if item['worse'] != old['worse'] or not isclose(item['delta'], old['delta_usdt'], abs_tol=1e-6):
                raise ValueError('timing mismatch')
    return results


if __name__ == '__main__':
    print(json.dumps(run(*map(Path,sys.argv[1:])), indent=2, allow_nan=False))
