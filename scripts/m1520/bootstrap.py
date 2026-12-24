"""M15.20 paired circular bootstrap of fixed trade ledgers, plan #2474."""
import numpy as np
import pandas as pd

_START = pd.Timestamp('2021-12-01', tz='UTC')
_END = pd.Timestamp('2026-11-30', tz='UTC')
_MONDAY = _START - pd.Timedelta(days=_START.dayofweek)
_WEEKS = (_END - _MONDAY).days // 7 + 1


def _weekly(frame):
    if len(frame) == 0:
        return np.zeros(_WEEKS)
    days = pd.to_datetime(frame['day'], format='%Y-%m-%d', utc=True)
    net = frame['net'].to_numpy(dtype=float)
    if not days.between(_START, _END).all() or not np.isfinite(net).all():
        raise ValueError('Entry dates must be in scope and net values finite')
    index = (days - _MONDAY).dt.days.to_numpy() // 7
    return np.bincount(index, weights=net, minlength=_WEEKS)


def _share(weekly):
    """Top-five share of total positive weekly net in percent, NaN if undefined."""
    profits = np.maximum(weekly, 0.)
    best = np.partition(profits, -5, axis=-1)[..., -5:].sum(axis=-1)
    total = profits.sum(axis=-1)
    return np.divide(100. * best, total, out=np.full_like(total, np.nan), where=total > 0)


def compare(base, candidate):
    """Candidate minus base, USDT per calendar week and percentage points.

    Resample matching weeks, including empty weeks and partial boundary weeks.
    Net intervals use all draws. Concentration intervals use only draws in
    which both ledgers contain at least one profitable week.
    """
    a, b = _weekly(base), _weekly(candidate)
    diff = b - a
    rng = np.random.default_rng(1520)
    starts = rng.integers(_WEEKS, size=(5000, (_WEEKS + 3) // 4, 1))
    idx = ((starts + np.arange(4)) % _WEEKS).reshape(5000, -1)[:, :_WEEKS]
    low, high = np.percentile(diff[idx].mean(axis=1), [2.5, 97.5])
    shares = _share(b[idx]) - _share(a[idx])
    valid = shares[np.isfinite(shares)]
    sl, sh = np.percentile(valid, [2.5, 97.5]) if valid.size else (np.nan, np.nan)
    return dict(weeks=_WEEKS, delta=float(diff.mean()), low=float(low), high=float(high),
                share_delta=float(_share(b) - _share(a)), share_low=float(sl),
                share_high=float(sh), valid=int(valid.size))
