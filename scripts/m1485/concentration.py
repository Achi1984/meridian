"""M14.85. Entry-week concentration on the common set of complete D30+ events."""
import numpy as np
import pandas as pd

START, END = pd.Timestamp('2021-12-01', tz='UTC'), pd.Timestamp('2026-11-30', tz='UTC')
MONDAY = START - pd.Timedelta(days=START.weekday())
GRID = pd.date_range(MONDAY, END, freq='W-MON')
STRATEGIES = ('short', 'long', 'momentum', 'breakout')


def _top5(w):
    """Last axis holds weekly profits. Return amount and share in percent."""
    pos = np.maximum(w, 0.)
    best = np.partition(pos, -5, axis=-1)[..., -5:].sum(axis=-1)
    total = pos.sum(axis=-1)
    pct = np.divide(100 * best, total, out=np.full_like(total, np.nan, dtype=float),
                    where=total > 0)
    return best, pct


def _draws(w):
    """One block index matrix per batch shared by every strategy."""
    n = len(GRID)
    rng = np.random.default_rng(1485)
    for _ in range(20):
        starts = rng.integers(n, size=(250, (n + 3) // 4, 1))
        idx = ((starts + np.arange(4)) % n).reshape(250, -1)[:, :n]
        yield _top5(w[:, idx])[1]


def analyze(df):
    """Return descriptive summary and paired differences in percentage points."""
    x = df.loc[df.age >= 30].reset_index(drop=True)
    dates = pd.to_datetime(x.day, format='%Y-%m-%d', utc=True)
    if x.empty or not dates.between(START, END).all() or x.duplicated(['coin', 'day']).any():
        raise ValueError('Missing, duplicate or out-of-range event')
    if not x[['momentum', 'breakout']].isin([-1, 0, 1]).all().all():
        raise ValueError('Invalid reference signal')
    if not np.isfinite(x[['long', 'short', 'long2', 'short2']].to_numpy(dtype=float)).all():
        raise ValueError('Missing net result')
    weeks = (dates - MONDAY).dt.days.to_numpy() // 7
    signals = np.stack([-np.ones(len(x)), np.ones(len(x)), x.momentum, x.breakout])

    def aggregate(suffix):
        net = np.where(signals > 0, x['long' + suffix],
                       np.where(signals < 0, x['short' + suffix], 0.))
        return np.stack([np.bincount(weeks, weights=row, minlength=len(GRID)) for row in net])

    w, stress = aggregate(''), aggregate('2')
    best, pct = _top5(w)
    best2, pct2 = _top5(stress)
    summary = pd.DataFrame(dict(
        strategy=STRATEGIES, events=len(x), trades=(signals != 0).sum(axis=1),
        active_weeks=[len(np.unique(weeks[s != 0])) for s in signals],
        positive_weeks=(w > 0).sum(axis=1), net=w.sum(axis=1),
        top5=best, share_pct=pct, ex5=w.sum(axis=1) - best,
        double=stress.sum(axis=1), share2_pct=pct2, stress_ex5=stress.sum(axis=1) - best2,
    ))
    draws = np.concatenate(list(_draws(w)), axis=1)
    rows = []
    for i in (0, 1):
        for j in (2, 3):
            delta = draws[i] - draws[j]
            valid = delta[np.isfinite(delta)]
            ci = np.percentile(valid, [2.5, 97.5, .5, 99.5]) if len(valid) else [np.nan] * 4
            rows.append(dict(strategy=STRATEGIES[i], reference=STRATEGIES[j],
                             diff_pp=pct[i] - pct[j], valid=len(valid),
                             low95=ci[0], high95=ci[1], low99=ci[2], high99=ci[3]))
    return summary, pd.DataFrame(rows)
