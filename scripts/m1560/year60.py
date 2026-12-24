"""M15.56, plan #2498. Compare entry years on the frozen reference ledger."""
from pathlib import Path

import numpy as np
import pandas as pd


def _phases():
    keys = ['coin', 'day', 'age', 'phase', 'status']
    panel = pd.concat(pd.read_csv(p, usecols=keys) for p in sorted(
        (Path(__file__).resolve().parents[1] / 'm1485').glob('panel????.csv')))
    return panel.query("status=='ok' and age in [7,30]").drop(columns='status')


def profile(g):
    winners = g.net[g.net > 0]
    losses = g.net[g.net < 0]
    return dict(n=len(g), first=g.day.min(), last=g.day.max(), net=g.net.sum(),
                net_per_trade=g.net.mean(), wins=len(winners), losses=len(losses),
                win_pct=100 * len(winners) / len(g), avg_gain=winners.mean(),
                avg_loss=losses.mean(), stops=(g.hour < 120).sum(),
                stop_pct=100 * (g.hour < 120).mean(), price=g.price.sum(),
                funding=g.credit.sum(), costs=g.fees.sum(),
                price_per_trade=g.price.mean(), funding_per_trade=g.credit.mean(),
                costs_per_trade=g.fees.mean())


def effects(a, b):
    """First change count at the 2025 mean, then mean at the 2026 count."""
    count = (len(b) - len(a)) * a.net.mean()
    per_trade = len(b) * (b.net.mean() - a.net.mean())
    delta = b.net.sum() - a.net.sum()
    np.testing.assert_allclose(delta, count + per_trade, atol=1e-8)
    return dict(delta=delta, count_effect=count, per_trade_effect=per_trade)


def analyze(z):
    x = z[['coin','day','age','hour','net','price','credit','fees']].copy()
    d = pd.to_datetime(x.day, format='%Y-%m-%d', utc=True, errors='raise')
    if d.isna().any() or (d >= pd.Timestamp('2026-11-26', tz='UTC')).any():
        raise ValueError('Entry is outside the completed 120-hour window')
    if not x.hour.between(0,120).all() or not np.isfinite(x[['net','price','credit','fees']]).all().all():
        raise ValueError('Incomplete ledger')
    np.testing.assert_allclose(x.net, x.price + x.credit - x.fees, atol=3e-8)
    x['year'], x['month'] = d.dt.year, d.dt.month
    x = x[x.year.isin([2025,2026])].merge(_phases(), on=['coin','day','age'],
                                           how='left', validate='one_to_one')
    if not x.phase.isin(['up','down','flat']).all():
        raise ValueError('Missing BTC phase')
    records, changes = [], []
    for period, frame in [('available', x), ('jan_aug', x[x.month <= 8])]:
        by_year = {}
        for year, g in frame.groupby('year'):
            by_year[year] = g
            key = dict(period=period, year=year)
            records.append(dict(**key, age='all', phase='all', **profile(g)))
            for age, part in g.groupby('age'):
                records.append(dict(**key, age=age, phase='all', **profile(part)))
            for phase, part in g.groupby('phase'):
                records.append(dict(**key, age='all', phase=phase, **profile(part)))
            for (age,phase), part in g.groupby(['age','phase']):
                records.append(dict(**key, age=age, phase=phase, **profile(part)))
        if set(by_year) != {2025,2026}:
            raise ValueError('Both years must have trades in each window')
        changes.append(dict(period=period, **effects(by_year[2025], by_year[2026])))
    summary = pd.DataFrame(records)
    change = pd.DataFrame(changes)
    summary.to_csv('year_profiles.csv', index=False, float_format='%.8f')
    change.to_csv('year_effects.csv', index=False, float_format='%.8f')
    return summary, change
