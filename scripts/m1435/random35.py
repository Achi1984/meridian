"""M14.33 random exclusion diagnostics, plan #2423. No bot dependencies.

Each control drops the same number of *signals*, not necessarily executions.
Exits and funding post before entries. The cached net already includes both
fees and funding. Quantiles interpolate linearly over sorted simulated nets.
"""
import csv
from collections import defaultdict
from datetime import datetime, timezone
from heapq import heappop, heappush
import json
from math import isfinite
from pathlib import Path
import random
from statistics import median, quantiles
import sys

SEED, DRAWS = 2433, 5000
START, STOP = 1735689600, 1796083200
COST = 1000.7  # principal and 7 bp entry fee per 1,000 USDT


def prepare(rows):
    prepared = []
    ids = set()
    previous = None
    for row in rows:
        t, end, coin = row['t'], row['end'], row['coin']
        if (not START <= t < end < STOP or end-t not in (14400,28800)
                or t % 900 or row['id'] in ids or not isfinite(row['net'])
                or (previous is not None and (t, coin) <= previous)
                or type(row['conflict']) is not bool):
            raise ValueError('scope, order or invalid trade')
        ids.add(row['id'])
        previous = (t, coin)
        paid = 0.
        flows = []
        stamps = set()
        for stamp, funding in row['funding']:
            if not t < stamp <= end or not isfinite(funding) or stamp in stamps:
                raise ValueError('funding')
            stamps.add(stamp)
            # Exit-time funding is already in net. No temporary debit needed.
            if stamp < end:
                flows.append((stamp, -funding))
                paid += funding
        prepared.append((t, coin, frozenset(row['blocks']) | {coin}, flows,
                         end, COST + row['net'] + paid))
    return prepared


def replay(prepared, removed):
    cash = 4000.
    opened, queue = set(), []
    count = 0
    for i, (t, coin, blocks, flows, end, credit) in enumerate(prepared):
        if i in removed:
            continue
        while queue and queue[0][0] <= t:
            _, closing, amount = heappop(queue)
            if closing:
                opened.remove(closing)
            cash += amount
        if len(opened) >= 4 or cash <= 1e-8 or not opened.isdisjoint(blocks):
            continue
        scale = min(1., cash/COST)
        cash -= COST*scale
        count += 1
        opened.add(coin)
        for stamp, movement in flows:
            heappush(queue, (stamp, '', scale*movement))
        heappush(queue, (end, coin, credit*scale))
    return cash + sum(value for _, _, value in queue) - 4000., count


def groups(rows, stratified):
    bins = defaultdict(list)
    for i, row in enumerate(rows):
        if stratified:
            dt = datetime.fromtimestamp(row['t'], timezone.utc)
            key = row['coin'], dt.year, dt.month
        else:
            key = 'all'
        bins[key].append(i)
    return [(v, sum(rows[i]['conflict'] for i in v)) for v in bins.values()]


def simulate(rows):
    candidates = prepare(rows)
    veto = {i for i, row in enumerate(rows) if row['conflict']}
    base, fills = replay(candidates, set())
    if (len(rows), len(veto), round(base, 2), fills) != (871, 272, 919.66, 575):
        raise ValueError('unexpected M14.30 baseline')
    target, trades = replay(candidates, veto)
    for stratified in (False, True):
        rng = random.Random(SEED)
        strata = [(v, k) for v, k in groups(rows, stratified) if k]
        nets, counts = [], []
        for _ in range(DRAWS):
            mask = {i for v, k in strata for i in rng.sample(v, k)}
            net, n = replay(candidates, mask)
            nets.append(net)
            counts.append(n)
        cuts = quantiles(nets, n=40, method='inclusive')
        ge = sum(x >= target-1e-8 for x in nets)
        yield dict(control='coin_month' if stratified else 'uniform',
                   seed=SEED, draws=DRAWS, dropped=len(veto), veto_net=round(target,2),
                   veto_trades=trades, median_trades=median(counts), p025=round(cuts[0],2),
                   median=round(median(nets),2), p975=round(cuts[-1],2),
                   count_ge=ge, share_ge=ge/DRAWS)


if __name__ == '__main__':
    data = list(simulate(json.loads(Path(sys.argv[1]).read_text())))
    with open('random.csv', 'w', newline='') as f:
        out = csv.DictWriter(f, fieldnames=data[0], lineterminator='\n')
        out.writeheader()
        out.writerows(data)
