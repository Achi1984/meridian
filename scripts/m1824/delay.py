"""M18.24 delayed short entries, using the existing M13.44 archives offline.

All times are absolute minute offsets from D. The final available opening
price remains D + 120 h. Fees per unit, stop distance and signal do not change.
"""
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo
import os
import sys
import numpy as np
import pandas as pd

sys.dont_write_bytecode = True
HERE = Path(__file__).absolute().parent
LAGS = (0, 1, 5, 15)


def guard():
    if datetime.now(ZoneInfo('Europe/Vienna')).year >= 2027:
        raise SystemExit('closed')


def offline(*args):
    raise FileNotFoundError('No network fallback allowed')


def short(a, d):
    """Specialization of engine.dyn(a, -1, d) for a shortened time horizon."""
    p = a[:, 0]
    hit = np.where(-(a[:-1, 1] - 1) <= -d + 1e-13)[0]
    t = hit[0]+1 if len(hit) else len(a)-1
    fill = max(1+d, p[t-1], p[t]) if len(hit) else p[t]
    take = np.where(-(a[:t, 3]-1) >= d)[0]
    j = 7201
    if len(take) and take[0]+2 < t:
        j = take[0]+2
        best = np.minimum.accumulate(np.r_[p[j], a[j:t-1, 2]])
        levels = np.minimum(1, best+d)
        ix = np.where(a[j:t, 1] >= levels)[0]
        if len(ix):
            k = ix[0]
            t = j+k+1
            fill = max(levels[k], p[t-1], p[t])
    return int(t), int(j), float(fill)


def run():
    guard()
    source = HERE.parent / 'v44'
    os.chdir(source)
    sys.path.insert(0, str(source))
    guard()
    import engine
    engine.patch = engine.api = engine.fetch = offline
    guard()
    frame = pd.read_pickle('data')
    ref = frame.loc[frame.h == 120,
                    'id day c St Sj Sfill S fee stop'.split()].copy()
    guard()
    signals = pd.read_csv('events18.csv', usecols=['id', 'S2'], float_precision='round_trip')
    ref = ref.merge(signals, on='id', validate='1:1')
    assert len(ref) == 15127
    assert ref.day.between('2021-12-01', '2026-11-24').all()
    guard()
    series = np.memmap('series', dtype='<f8', mode='r', shape=(16568,2,7201))
    records = []
    for r in ref.sort_values(['c','day']).itertuples():
        guard()
        _, a, f, _ = engine.window(r.c, r.day)
        guard()
        assert np.array_equal(a[:,0], series[r.id,0])
        assert np.array_equal(f, series[r.id,1])
        for lag in LAGS:
            price, f0 = a[lag,0], f[lag]
            x = a[lag:] / price
            t, j, fill = short(x, r.stop)
            if lag == 0:
                assert (t,j,fill) == engine.dyn(a,-1,r.stop)
                assert (t,j,fill) == (r.St,r.Sj,r.Sfill)
            t += lag
            if j < 7201:
                j += lag
            assert lag < t <= 7200 and (j == 7201 or lag < j < t)
            ex = fill if j == 7201 else (fill+a[j,0]/price)*.5
            funding = (f[t]-f0)/price
            if j < t:
                funding = .5*(funding+(f[j]-f0)/price)
            fee = r.fee*(1+ex)
            returns = [-(ex-1-funding)-mult*fee for mult in (1,2,3)]
            if lag == 0:
                assert abs(returns[0]-r.S) < 1e-12
                assert abs(returns[1]-r.S2) < 1e-12
            records.append((r.id,lag,t,j,fill,price,f0,*returns))
    q = pd.DataFrame(records, columns='id lag t j fill price f0 ret ret2 ret3'.split())
    assert len(q) == 15127*len(LAGS) and not q.duplicated(['id','lag']).any()
    assert np.isfinite(q.values).all()
    guard()
    q.sort_values(['id','lag']).to_csv(HERE / 'delay.csv',index=False)
    print(q.groupby('lag').size().to_dict(), 'lag 0 exact, series and funding matched')


if __name__ == '__main__':
    run()
