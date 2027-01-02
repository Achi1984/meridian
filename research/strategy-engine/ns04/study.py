"""NS04. Daily closes as price proxies, no execution claim."""
from datetime import date, timedelta
from decimal import Decimal as D
from pathlib import Path
from hashlib import sha256
from itertools import accumulate
import csv
import json

DAY = timedelta(days=1)
SHA = '9b707c7b119e8ff1bff6c26c0dcf55690ee982783a63acf8eaa27bbde4cc98ae'


def load(path):
    if sha256(path.read_bytes()).hexdigest() != SHA:
        raise ValueError('input')
    prices = {}
    with path.open() as f:
        for i, row in enumerate(csv.DictReader(f)):
            t, p, m = map(int, row.values())
            d = date(2023, 11, 1) + i*DAY
            if (d-date(1970, 1, 1)).days*86400 != t or p <= 0 or m != 1440:
                raise ValueError(d)
            prices[d] = p
    if len(prices) != 1126:
        raise ValueError('coverage')
    return prices


def arm(old, now):
    if now//50000 > old//50000:
        return 'half' if (now//50000) % 2 else 'full'


def net(buy, sell, bp):
    ratio = D(sell)/buy
    return 1000*(ratio-1-(1+ratio)*D(bp)/10000)


def metrics(xs):
    if not xs:
        raise ValueError('no trades')
    peak = dd = D(0)
    for x in accumulate(xs):
        peak = max(peak, x)
        dd = max(dd, peak-x)
    return [len(xs), sum(xs), sum(xs)/len(xs), sum(sorted(xs)[:-3]), dd]


def run(path):
    import reference
    p = load(path)
    independent = reference.rebuild(path)
    report = {}
    export = []
    for period, start, end in [('dev', date(2024,1,1), date(2026,1,1)),
                               ('check', date(2026,1,1), date(2026,12,1))]:
        for bp in (11, 33):
            arms = {'full': [], 'half': []}
            for offset in range((end-start).days):
                d = start + offset*DAY
                tag = arm(p[d-3*DAY], p[d-2*DAY])
                key = (str(d), bp)
                if tag is None:
                    if key in independent:
                        raise ValueError(key)
                    continue
                value = net(p[d-DAY], p[d], bp)
                other, exact = independent.pop(key)
                if tag != other or abs(float(value)-float(exact)) > 1e-10:
                    raise ValueError(key)
                arms[tag].append((value, exact))
                export.append([str(d), bp, tag, p[d-DAY], p[d], f'{value:.10f}'])
            stats = {}
            for tag, pairs in arms.items():
                values, exact = zip(*pairs)
                row = metrics(values)
                if any(abs(float(x)-float(y)) > 1e-9 for x,y in
                       zip(row, reference.stats(exact), strict=True)):
                    raise ValueError('summary')
                stats[tag] = dict(zip(['n','net','mean','without_best_3','drawdown'],
                                      [round(float(x), 6) for x in row]))
            a, b = stats['full'], stats['half']
            tests = dict(sample=min(a['n'], b['n'])>=30, cash=a['net']>0,
                         control=a['mean']>b['mean'], concentration=a['without_best_3']>0,
                         limit=a['drawdown']<=200)
            report[f'{period}_{bp}'] = dict(**stats, failed=[k for k,v in tests.items() if not v])
    if independent:
        raise ValueError('unmatched')
    with open('trades.csv','w') as f:
        w = csv.writer(f, lineterminator='\n')
        w.writerow(['exit_day','bp','arm','buy_cents','sell_cents','model_net'])
        w.writerows(export)
    return report


if __name__ == '__main__':
    print(json.dumps(run(Path('daily.csv')), indent=2))
