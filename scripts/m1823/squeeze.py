"""M18.23. Offline, ex-post diagnostics only. No account or strategy changes."""
from datetime import datetime
from zoneinfo import ZoneInfo
from functools import lru_cache
from zipfile import ZipFile
from pathlib import Path
import numpy as np
import pandas as pd

SOURCE = Path('../v44')
CHECKPOINTS = np.array([0, 60, 1440, 7200])


def guard():
    if datetime.now(ZoneInfo('Europe/Vienna')).year >= 2027:
        raise SystemExit('closed')


@lru_cache(maxsize=3)
def bars(c, month):
    guard()
    assert '2021-12' <= month <= '2026-11'
    with np.load(SOURCE / 'cache' / f'{c}-{month}.npz') as raw:
        t = np.r_[raw['t0'], raw['t']].cumsum().astype(int)
        data = raw['v'][raw['i'][:, :2]]
    return t, data


def path_ohl(c, day):
    guard()
    assert pd.Timestamp('2021-12-01') <= day <= pd.Timestamp('2026-11-24')
    t0 = int(day.value // 60000000000)
    out = np.full((7201, 2), np.nan)
    for m in sorted({str(day + pd.Timedelta(days=i))[:7] for i in [0,5]}):
        t, data = bars(c, m)
        start, end = t.searchsorted([t0, t0 + 7201])
        out[t[start:end]-t0] = data[start:end]
    repaired = 0
    for d in np.unique(np.flatnonzero(np.isnan(out[:, 0])) // 1440):
        label = str(day + pd.Timedelta(days=int(d)))[:10]
        guard()
        with ZipFile(SOURCE / 'patch' / f'{c}-1m-{label}.zip') as z:
            guard()
            for row in z.read(z.namelist()[0]).decode().splitlines():
                line = row.split(',')
                if line[0].isdigit():
                    idx = int(line[0]) // 60000 - t0
                    if 0 <= idx <= 7200:
                        out[idx] = [float(line[1]), float(line[2])]
        repaired += 1
    assert np.isfinite(out).all() and (out > 0).all()
    return out, repaired


def run():
    guard()
    events = pd.read_csv(SOURCE / 'events18.csv', usecols=['id', 'c', 'day'], parse_dates=['day'])
    guard()
    frozen = pd.read_pickle(SOURCE / 'data')
    ref = frozen[frozen.h == 120][['id', 'day', 'c', 'stop', 'open', 'St', 'Sj']]
    events = events.merge(ref, on=['id', 'day', 'c'], validate='1:1')
    assert len(events) == 15127
    rows = []
    repaired = 0
    for r in events.sort_values(['c','day']).itertuples():
        guard()
        path, n = path_ohl(r.c, r.day)
        repaired += n
        assert abs(path[0,0] / r.open - 1) <= 1e-5
        raw = path[CHECKPOINTS[1:],0] / path[0,0] - 1
        high = path[:1440,1] / path[0,0]
        # M13.44 initial short stop, same floating point tolerance as dyn().
        hit = np.flatnonzero(high - 1 >= r.stop - 1e-13)
        if r.Sj > 1440:
            assert bool(len(hit)) == (r.St <= 1440)
            if len(hit):
                assert hit[0] + 1 == r.St
        rows.append((r.id, *raw, int(len(hit) > 0)))
    result = pd.DataFrame(rows, columns=['id','raw1','raw24','raw120','hit']).sort_values('id')
    baseline = frozen.pivot(index='id', columns='h',values='raw').loc[result.id, [1,24,120]]
    np.testing.assert_array_equal(result[['raw1','raw24','raw120']].to_numpy(), baseline.to_numpy())
    guard()
    result.to_csv('squeeze.csv', index=False)
    print('rows', len(result), 'patches', repaired, 'no early partial', (events.Sj>1440).sum(),
          'hits', result.hit.sum(), 'symbols', events.c.nunique(), 'days', events.day.nunique())


if __name__ == '__main__':
    run()
