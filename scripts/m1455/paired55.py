"""Paired, four-week circular block bootstrap of fixed weekly P&L differences.

Inputs are entry-week totals, Jan 1 2023 to Nov 30 2026, including partial
boundary weeks. Annual splits follow ISO weeks (Jan 1 2023 belongs to 2023
in this sample). No path, signal or account is refitted during resampling.
"""
import csv
from datetime import date, timedelta
from math import fsum, isfinite
from random import Random
from statistics import quantiles


def calendar():
    first = date(2023, 1, 1)
    monday = first - timedelta(days=first.weekday())
    weeks = {}
    while monday <= date(2026, 11, 30):
        year, week, _ = monday.isocalendar()
        weeks[f'{year}-{week:02}'] = max(first.year, year)
        monday += timedelta(weeks=1)
    return weeks


def intervals(values):
    rng = Random(2455)
    n = len(values)
    full, remainder = divmod(n, 4)
    ring = values + values[:3]
    block = [fsum(ring[i:i+4]) for i in range(n)]
    tail = [fsum(ring[i:i+remainder]) for i in range(n)]
    draws = []
    for _ in range(10000):
        amount = fsum(block[rng.randrange(n)] for _ in range(full))
        draws.append(amount + (tail[rng.randrange(n)] if remainder else 0))
    q = quantiles(draws, n=100, method='inclusive')
    return round(q[4], 2), round(q[94], 2)


def compare(rows):
    weeks = calendar()
    groups = {'old': {}, 'new': {}}
    for r in rows:
        key, w = r['basket'], r['week']
        if key not in groups or w not in weeks or w in groups[key]:
            raise ValueError('unexpected or duplicate basket-week')
        values = {k: float(r[k]) for k in ('pause7', 'extend7', 'trail7')}
        if not all(map(isfinite, values.values())):
            raise ValueError('invalid P&L')
        groups[key][w] = values
    if len(weeks) != 206 or any(g.keys() != weeks.keys() for g in groups.values()):
        raise ValueError('incomplete weekly ledger')
    output = []
    for basket, g in groups.items():
        for rule in ('extend7', 'trail7'):
            v = [g[w][rule] - g[w]['pause7'] for w in weeks]
            lo, hi = intervals(v)
            years = {f'delta_{y}': round(fsum(d for d, yr in zip(v, weeks.values())
                                             if yr == y), 2) for y in range(2023, 2027)}
            output.append(dict(basket=basket, rule=rule, delta=round(fsum(v), 2),
                               p05=lo, p95=hi, **years))
    return output


if __name__ == '__main__':
    with open('weekly.csv', newline='') as source:
        results = compare(csv.DictReader(source))
    with open('paired.csv', 'w', newline='') as destination:
        writer = csv.DictWriter(destination, fieldnames=results[0], lineterminator='\n')
        writer.writeheader()
        writer.writerows(results)
