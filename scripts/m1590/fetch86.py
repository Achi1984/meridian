"""Hourly paths for the M15.86 runner candidates. python fetch86.py DAYS OUT_PREFIX PART(0|1)"""
import gzip, json, sys
from concurrent.futures import ThreadPoolExecutor
sys.path.insert(0, '../m1580')
from engine80 import daily
from fetch80 import collect
import numpy as np, pandas as pd


def candidates(days):
    """One row per coin day with 21 prior days, known before the entry at open D."""
    parts = []
    for c, p in sorted(days.items()):
        x = pd.DataFrame.from_dict(p, orient='index', columns=['o', 'c', 'v'])
        x.index = pd.to_datetime(x.index)
        x = x.sort_index()
        age = np.arange(1, len(x) + 1)
        first = x.index[0]
        x = x.asfreq('D')
        prior = x.o.shift(1)
        x['breakout'] = x.o > prior.rolling(20, min_periods=20).max()
        x['ratio'] = x.v.shift(1) / x.v.shift(2).rolling(20, min_periods=20).median()
        x['full'] = x.o.rolling(21, min_periods=21).min().gt(0) & x.v.shift(1).rolling(21, min_periods=21).min().gt(0)
        # highest open of the next ten days, NaN when the path is incomplete
        x['ahead'] = x.o[::-1].rolling(10, min_periods=10).max()[::-1].shift(-1) / x.o - 1
        x['age'] = (x.index - first).days + 1
        parts.append(x.assign(coin=c))
    x = pd.concat(parts)
    x = x[x.full & (x.index >= '2022-01-01') & (x.index <= '2026-11-10')]
    x['day'] = x.index.strftime('%Y-%m-%d')
    return x.reset_index(drop=True)[['coin', 'day', 'age', 'breakout', 'ratio', 'ahead', 'o']]


def signals(x):
    s = x[x.breakout & (x.ratio >= 3)]
    return s.sort_values(['day', 'ratio', 'coin'], ascending=[True, False, True])


if __name__ == '__main__':
    s = signals(candidates(daily(sys.argv[1])))
    print(len(s), 'signals in total', flush=True)
    # Four slots and at most four held coins: the first eight per day decide the replay exactly.
    s = s.groupby('day', sort=False).head(8)
    print(len(s), 'signals', s.coin.nunique(), 'coins', flush=True)
    part = int(sys.argv[3]); half = len(s) // 2
    s = s.iloc[half:] if part else s.iloc[:half]
    with ThreadPoolExecutor(32) as pool, gzip.open(f'{sys.argv[2]}{part}.jsonl.gz', 'wt') as f:
        for item in pool.map(collect, list(zip(s.coin, s.day))):
            f.write(json.dumps(item, separators=(',', ':')) + '\n')
    print('done', flush=True)
