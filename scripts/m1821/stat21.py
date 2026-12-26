"""M18.21 / #2555. Paired inference on frozen historical weeks.

Run from scripts/m1821 with OPENBLAS_NUM_THREADS=1 python stat21.py --check
to reproduce tests.csv using sums.csv alone. Without --check, read the
isolated local event and account inputs. No network or operational writes.
"""
from datetime import datetime
from zoneinfo import ZoneInfo
from itertools import product
import argparse

import numpy as np
import pandas as pd

CELLS = list(product((-1, 1), (1, 2)))
KEYS = ['b', 'week', 'phase']
STRATS = list('ARUG')
N = 100_000


def guard():
    if datetime.now(ZoneInfo('Europe/Vienna')).year >= 2027:
        raise SystemExit('closed')


def read(path, **kw):
    guard()
    return pd.read_csv(path, float_precision='round_trip', **kw)


def weeks(b):
    begin, end = [('2021-11-29', '2023-12-25'), ('2024-01-01', '2026-11-30')][b]
    return pd.date_range(begin, end, freq='W-MON')


def prefix(s, c):
    return ('L' if s == 1 else 'S') + ('2' if c == 2 else '')


def aggregate(q, w):
    q = q.rename(columns={'block': 'b'}).copy()
    assert q.id.is_unique and q.day.max() <= pd.Timestamp('2026-11-24')
    assert set(q.b) == {0, 1} and q.phase.isin([1, 2, 3]).all()
    assert q.groupby('day').phase.nunique().max() == 1
    assert np.isfinite(q[['L','S','L2','S2']]).all().all()
    q['week'] = q.day - pd.to_timedelta(q.day.dt.weekday, unit='D')
    by = q.groupby(KEYS)
    out = by[['S', 'S2', 'L', 'L2']].sum()
    out.insert(0, 'n', by.size())
    assert w.b.isin([0, 1]).all() and w.s.isin([-1, 1]).all() and w.c.isin([1, 2]).all()
    assert w.phase.isin([1, 2, 3]).all() and np.isfinite(w[STRATS]).all().all()
    assert not w.duplicated(KEYS + ['s', 'c']).any()
    for b in (0, 1):
        for x in (q, w):
            assert x.loc[x.b == b, 'week'].isin(weeks(b)).all()
    for s, c in CELLS:
        part = w[(w.s == s) & (w.c == c)].set_index(KEYS)[STRATS]
        assert (part[~part.index.isin(out.index)] == 0).all().all()
        out = out.join(part.add_prefix(prefix(s, c) + '_'))
    # Sparse table. Missing phase-weeks have no signals or entry PnL.
    return out.fillna(0).reset_index()


def matrix(q, b):
    calendar = weeks(b)
    rows = q[q.b == b]
    assert rows.week.isin(calendar).all()
    arrays, keys = [], []
    for s, c in CELLS:
        k = prefix(s, c)
        for phase in range(4):
            part = rows if phase == 0 else rows[rows.phase == phase]
            m = part.groupby('week').sum(numeric_only=True).reindex(calendar, fill_value=0)
            a, r, u, g = (m[k + '_' + name].to_numpy() for name in STRATS)
            # All-signal mean is pooled, not an average of weekly averages.
            # Account comparisons stay paired on the full calendar.
            for test, values in [('signal', m[k].to_numpy()), ('A', a), ('A-R', a-r),
                                 ('U-A', u-a), ('G-A', g-a)]:
                keys.append((b, s, c, phase, test))
                arrays.extend([values, m.n.to_numpy() if test == 'signal' else np.ones(len(m))])
    data = np.column_stack(arrays)
    assert data.shape == ((109, 153)[b], 160) and np.isfinite(data).all()
    return data, keys


def block_test(q, b):
    mat, keys = matrix(q, b)
    rng = np.random.default_rng(1821 + b)
    n = len(mat)
    draws = np.empty((N, len(keys)))

    def ratio(z):
        with np.errstate(divide='ignore', invalid='ignore'):
            return z[..., ::2] / z[..., 1::2]

    total = mat.sum(axis=0)
    obs = ratio(total)
    for start in range(0, N, 2000):
        guard()
        size = min(2000, N-start)
        first = rng.integers(n, size=(size, (n+3)//4, 1))
        idx = ((first + np.arange(4)) % n).reshape(size, -1)[:, :n]
        count = np.zeros((size, n))
        np.add.at(count, (np.arange(size)[:, None], idx), 1)
        draws[start:start+size] = ratio(count @ mat)
    rows = []
    for i, key in enumerate(keys):
        # A non-zero contrast is conservative evidence of account activity.
        # This threshold never removes a week from any bootstrap draw.
        active = np.count_nonzero(mat[:, 2*i+1] if key[-1]=='signal' else mat[:, 2*i])
        z = draws[:, i]
        z = z[np.isfinite(z)]
        p = 1.
        lo = hi = np.nan
        if active >= 10 and np.isfinite(obs[i]) and len(z) >= .99*N and np.ptp(z) > 1e-14:
            lo, hi = np.percentile(z, [2.5, 97.5])
            p = (1 + np.count_nonzero(abs(z - obs[i]) >= abs(obs[i])-1e-12)) / (1 + len(z))
        rows.append([*key, int(total[2*i+1]), n, active, obs[i], lo, hi, p])
    return rows


def holm(p):
    p = np.asarray(p)
    order = np.argsort(p)
    ans = np.ones(len(p))
    ans[order] = np.minimum(1, np.maximum.accumulate(p[order]*np.arange(len(p), 0, -1)))
    return ans


def inference(q):
    assert set(q.b) == {0,1} and q.phase.isin([1,2,3]).all()
    assert not q.duplicated(KEYS).any() and (q.n > 0).all()
    assert np.isfinite(q.drop(columns='week')).all().all()
    rows = block_test(q, 0) + block_test(q, 1)
    t = pd.DataFrame(rows, columns='b s c phase test n weeks active mean lo hi p'.split())
    assert len(t) == 160
    t['holm'] = holm(t.p)
    return t


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--check', action='store_true')
    check = parser.parse_args().check
    if not check:
        events = read('../v44/events18.csv', parse_dates=['day'],
                      usecols='id day phase block L S L2 S2'.split())
        assert len(events) == 15127
        w = read('weekly.csv', parse_dates=['week'])
        sums = aggregate(events, w)
        guard()
        sums.to_csv('sums.csv', index=False)
    sums = read('sums.csv', parse_dates=['week'])
    assert sums.groupby('b').n.sum().tolist() == [4766, 10361]
    t = inference(sums)
    if check:
        expected = read('tests.csv')
        pd.testing.assert_frame_equal(t, expected, check_exact=False, atol=1e-10, rtol=1e-10)
        print('160/160 reproduced')
    else:
        guard()
        t.to_csv('tests.csv', index=False)
        print('Holm < .05:', int((t.holm < .05).sum()))
        print(t.nsmallest(5, 'p').to_string(index=False))


if __name__ == '__main__':
    guard()
    main()
