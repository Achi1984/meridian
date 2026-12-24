"""M15.15 paired comparison of fixed historical ledgers, plan #2471."""
import numpy as np
import pandas as pd

_START = pd.Timestamp('2021-12-01', tz='UTC')
_END = pd.Timestamp('2026-11-30', tz='UTC')
_MONDAY = _START - pd.Timedelta(days=_START.dayofweek)
_WEEKS = (_END - _MONDAY).days // 7 + 1


def _weekly(frame):
    if frame.empty:
        return np.zeros(_WEEKS)
    days = pd.to_datetime(frame['day'], format='%Y-%m-%d', utc=True)
    net = frame['net'].to_numpy(dtype=float)
    if not days.between(_START, _END).all() or not np.isfinite(net).all():
        raise ValueError('Entry dates must be in scope and net values finite')
    week = (days - _MONDAY).dt.days.to_numpy() // 7
    return np.bincount(week, weights=net, minlength=_WEEKS)


def paired(base, filtered):
    """Mean weekly USDT difference including empty and partial calendar weeks.

    Sampling blocks of differences is equivalent to sampling both ledgers
    with the same indices. Portfolio admissions are not replayed within draws.
    """
    diff = _weekly(filtered) - _weekly(base)
    rng = np.random.default_rng(1515)
    starts = rng.integers(_WEEKS, size=(5000, (_WEEKS + 3) // 4, 1))
    blocks = (starts + np.arange(4)) % _WEEKS
    samples = diff[blocks.reshape(5000, -1)[:, :_WEEKS]].mean(axis=1)
    low, high = np.percentile(samples, [2.5, 97.5])
    return dict(weeks=_WEEKS, delta=float(diff.mean()), low=float(low), high=float(high))
