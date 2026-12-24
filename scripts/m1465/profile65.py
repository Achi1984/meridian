"""M14.61/63. Outcome profiles of filled pause7 trades, never signal inputs."""
import csv
from collections import defaultdict
from math import fsum, isfinite
from pathlib import Path
from statistics import median

HERE = Path(__file__).resolve().parent
FEATURES = ('coin_return', 'btc', 'eth', 'vol', 'turnover', 'funding')


def number(v):
    x = float(v)
    if not isfinite(x):
        raise ValueError('nonfinite observation')
    return x


def timestamp(v):
    t = int(v)
    if not 1672531200 <= t < 1796083200 or t % 900:
        raise ValueError('outside 15m research calendar')
    return t


def parse(rows):
    groups = defaultdict(list)
    seen = set()
    for r in rows:
        basket = r['basket']
        key = (r['coin'], timestamp(r['t']))
        if basket not in ('old', 'new', 'extra') or (basket, key) in seen:
            raise ValueError('unknown basket or duplicate fill')
        seen.add((basket, key))
        x = {k: (None if k == 'funding' and r[k] in ('', None)
                 else number(r[k])) for k in FEATURES + ('net', 'amount')}
        if x['amount'] <= 0:
            raise ValueError('invalid entry notional')
        x['key'] = key
        x['per1000'] = 1000 * x['net'] / x['amount']
        for k in ('btc', 'eth'):
            x['excess_' + k] = x['coin_return'] - x[k]
        groups[basket].append(x)
    return groups


def metrics(rows):
    n = len(rows)
    wins = sum(r['net'] > 0 for r in rows)
    return dict(n=n, wins=wins, losses=sum(r['net'] < 0 for r in rows),
                win_rate=round(wins/n, 6) if n else None,
                net=round(fsum(r['net'] for r in rows), 2),
                mean_per1000=round(fsum(r['per1000'] for r in rows)/n, 4) if n else None)


def profiles(groups):
    for basket, trades in groups.items():
        for label, rows in (
            ('all', trades),
            ('win', [r for r in trades if r['net'] > 0]),
            ('loss', [r for r in trades if r['net'] < 0]),
            ('big_win', [r for r in trades if r['per1000'] >= 30]),
        ):
            out = dict(basket=basket, group=label, **metrics(rows),
                       funding_n=sum(r['funding'] is not None for r in rows))
            for k in FEATURES + ('excess_btc', 'excess_eth', 'per1000'):
                values = [r[k] for r in rows if r[k] is not None]
                out['median_' + k] = round(median(values), 10) if values else None
            yield out


def oi_report(groups, observations):
    """Match coin and entry second. OI at t-65 and t-5 minutes, per M14.20."""
    index = {}
    for coin, t, earlier, later in observations:
        key = coin, timestamp(t)
        if key in index:
            raise ValueError('duplicate OI observation')
        a,b = (float(x) if x else None for x in (earlier,later))
        valid = all(v is not None and isfinite(v) and v > 0 for v in (a,b))
        index[key] = b > a if valid else None
    target = [x for x in groups['old'] if x['key'][1] >= 1735689600]
    observed = [x for x in target if index.get(x['key']) is not None]
    complete = [x for x in observed if x['funding'] is not None]
    meta = dict(basket='old', eligible=len(target), oi_n=len(observed),
                funding_n=sum(x['funding'] is not None for x in target),
                complete_n=len(complete),
                coverage=round(len(complete)/len(target), 6) if target else None)
    for rising, oi in ((True, 'up'), (False, 'flat_or_down')):
        for positive, funding in ((True, 'positive'), (False, 'nonpositive')):
            rows = [x for x in complete if index[x['key']] == rising
                    and (x['funding'] > 0) == positive]
            yield dict(**meta, oi=oi, funding=funding, **metrics(rows))


def write(name, rows):
    with (HERE/name).open('w', newline='') as f:
        writer = csv.DictWriter(f, fieldnames=rows[0], lineterminator='\n')
        writer.writeheader()
        writer.writerows(rows)


if __name__ == '__main__':
    with (HERE/'entries.csv').open() as f:
        groups = parse(csv.DictReader(f))
    with (HERE.parent/'m1420'/'oi.csv').open() as f:
        oi = list(oi_report(groups, csv.reader(f)))
    write('profile.csv', list(profiles(groups)))
    write('oi.csv', oi)
