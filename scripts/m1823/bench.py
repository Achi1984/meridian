"""M18.23 offline anchors for hedged M13.44, no live backend or downloads."""
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo
import os
import sys
import zipfile

import numpy as np
import pandas as pd

sys.dont_write_bytecode = True
HERE = Path(__file__).absolute().parent
BASE = pd.Timestamp('2021-12-01')
COINS = ('BTCUSDT', 'ETHUSDT')


def guard():
    if datetime.now(ZoneInfo('Europe/Vienna')).year >= 2027:
        raise SystemExit('closed')


def offline(*args):
    raise FileNotFoundError('offline, unavailable anchor patch', args)


def hours(symbol):
    # Independent market-trade hourly opens, not mark-price opens.
    series = {}
    for month in pd.period_range('2021-12', '2026-11', freq='M'):
        guard()
        path = HERE.parent / 'h18' / 'store' / f'{symbol}-1h-{month}.zip'
        with zipfile.ZipFile(path) as archive:
            guard()
            for row in archive.read(archive.namelist()[0]).splitlines():
                t, p, *_ = row.split(b',', 2)
                if not t.isdigit():
                    continue
                t = int(t)
                assert t % 3600000 == 0
                t //= 3600000
                assert t not in series
                series[t] = float(p)
    return pd.Series(series).sort_index()


def run():
    guard()
    source = HERE.parent / 'v44'
    os.chdir(source)
    sys.path.insert(0, str(source))
    guard()
    import engine
    engine.patch = engine.api = engine.fetch = offline
    guard()
    days = pd.read_csv('events18.csv', usecols=['day'], parse_dates=['day']).day
    days = pd.DatetimeIndex(sorted(days.unique()))
    assert len(days) == 1465 and days.min() >= BASE and days.max() <= pd.Timestamp('2026-11-24')
    guard()
    cols = ['day', 'btcvol', 'btcliq', 'ethvol', 'ethliq']
    info = pd.read_csv('beta.csv', usecols=cols, parse_dates=['day']).drop_duplicates().set_index('day')
    assert info.index.is_unique
    info = info.loc[days]
    assert (info > 0).all().all() and np.isfinite(info.values).all()
    costs = pd.DataFrame(index=days)
    data = np.zeros((1900, 2, 2, 7201), dtype='<f8')
    for num, symbol in enumerate(COINS):
        ticker = symbol[:3].lower()
        hourly = hours(symbol)
        ts = []
        vals = []
        fees = []
        for day in days:
            guard()
            pos = (day - BASE).days
            o, bars, funding, k = engine.window(symbol, day)
            p = bars[:, 0]
            assert p[0] == 1 and funding[0] == 0 and np.isfinite(funding).all()
            assert np.all(np.flatnonzero(np.diff(funding) != 0) % 60 == 59)
            assert np.isfinite(k) and k >= .001
            data[pos, num, 0, :] = p
            data[pos, num, 1, :] = funding
            fees.append(k + info.at[day, ticker+'vol'] * np.sqrt(100 / info.at[day, ticker+'liq']))
            ts.extend(int(day.timestamp() // 3600) + np.arange(121))
            vals.extend(p[::60] * o)
        s = pd.Series(vals, index=ts)
        z = s.groupby(level=0).agg(['min', 'max'])
        np.testing.assert_allclose(z['min'], z['max'], rtol=1e-12, atol=0)
        ref = hourly.loc[z.index].to_numpy()
        conflicts = z.index[~np.isclose(ref, z['min'].values, rtol=1e-8, atol=0)]
        print(symbol, len(ts), 'hourly checks,', len(z), 'distinct,', len(conflicts),
              'independent hourly discrepancies', pd.to_datetime(conflicts[:10], unit='h').tolist(), flush=True)
        costs[ticker+'_fee'] = fees
    guard()
    data.tofile(HERE / 'anchor.bin')
    guard()
    costs.to_csv(HERE / 'anchor.csv', index_label='day')
    print(len(costs), data.shape, data.nbytes)


if __name__ == '__main__':
    run()
