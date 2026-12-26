"""M18.22. Historical signal days, no outcomes or symbol mapping.

Run in scripts/m1822 using local M13.44 events and daily UTC opens.
A component defined by positive return correlation is not a named sector.
"""
from datetime import datetime
from zoneinfo import ZoneInfo
import numpy as np
import pandas as pd

PERIODS = [('2021-12-01', '2023-12-25'), ('2024-01-01', '2026-11-24')]


def guard():
    if datetime.now(ZoneInfo('Europe/Vienna')).year >= 2027:
        raise SystemExit('closed')


def concentration(prices):
    """31 daily opens from D-31 through D-1. Missing pairs invalidate both measures."""
    n = prices.shape[1]
    if n == 1:
        return 1., np.nan
    if prices.shape[0] != 31 or not np.isfinite(prices).all() or (prices <= 0).any():
        return np.nan, np.nan
    r = prices[1:] / prices[:-1] - 1
    if (np.ptp(r, axis=0) == 0).any():
        return np.nan, np.nan
    corr = np.corrcoef(r.T)
    if not np.isfinite(corr).all():
        return np.nan, np.nan
    i, j = np.triu_indices(n, 1)
    pairs = corr[i, j]
    graph = [set() for _ in range(n)]
    for u, v in zip(i[pairs >= .70], j[pairs >= .70]):
        graph[u].add(v)
        graph[v].add(u)
    remaining = set(range(n))
    largest = 0
    while remaining:
        queue = [remaining.pop()]
        size = 0
        while queue:
            u = queue.pop()
            size += 1
            new = graph[u] & remaining
            remaining.difference_update(new)
            queue.extend(new)
        largest = max(largest, size)
    return largest / n, pairs.mean()


def features(events, x):
    if events.duplicated(['day', 'c']).any() or events.isna().any().any():
        raise ValueError('invalid event key')
    if not x.columns.is_unique or not x.index.equals(pd.date_range(x.index.min(), x.index.max())):
        raise ValueError('price grid')
    counts = events.groupby('day').size()
    prior = pd.concat([counts.reindex(pd.date_range(lo, hi), fill_value=0)
                       .shift(1).rolling(6).sum() for lo, hi in PERIODS])
    rows = []
    for day, group in events.groupby('day'):
        guard()
        end = x.index.get_loc(day)
        if end < 31 or day not in prior.index:
            raise ValueError('date outside historical windows')
        # Last included open belongs to D-1. No D price in the calculation.
        prices = x.iloc[end-31:end].loc[:, group.c].to_numpy(dtype=float)
        cluster, paircorr = concentration(prices)
        rows.append((day, len(group), prior.at[day], cluster, paircorr))
    return pd.DataFrame(rows, columns=['day', 'N', 'prev6', 'cluster', 'paircorr'])


def main():
    guard()
    events = pd.read_csv('../v44/events.csv', usecols=['day', 'c'], parse_dates=['day'])
    guard()
    x = pd.read_pickle('../v44/x')
    if len(events) != 16568 or x.index.max() > pd.Timestamp('2026-11-30'):
        raise ValueError('unexpected archive')
    out = features(events, x)
    assert out.N.sum() == len(events) and out.day.is_unique
    guard()
    out.to_csv('features.csv', index=False)
    print(out.groupby(out.day.dt.year).agg({'N': ['size', 'sum'], 'prev6':'count',
                                             'cluster':'count', 'paircorr':'count'}))


if __name__ == '__main__':
    main()
