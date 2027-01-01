"""SA11–18. Risk-normalized TS61 model portfolios, never executable ETF quotes."""
import hashlib
from pathlib import Path

import numpy as np
import pandas as pd

DIGEST = '2477a3cfa5f58cb9128e526746448cf2d659a8573cf24ec72157a0d06020b028'
NAMES = ['RE81', 'RE134']
BASE = 1000.


def orders(p):
    """First close in a new month executes the prior close's monthly target."""
    if (p.index.has_duplicates or not p.index.is_monotonic_increasing or
            not np.isfinite(p).all().all() or (p <= 0).any().any()):
        raise ValueError('bad prices or index')
    vol = p.pct_change(fill_method=None).rolling(63).std(ddof=1) * np.sqrt(252)
    weight = (.05 / vol).clip(upper=1.)
    months = p.index.to_period('M')
    return weight.shift(1).loc[
        np.r_[False, months[1:] != months[:-1]]].dropna()


def simulate(p, targets, fee):
    """Units drift between closes. Solve for target weight after proportional fee."""
    if targets.empty or targets.index[0] >= p.index[-1]:
        raise ValueError('no common time after warmup')
    p = p.loc[targets.index[0]:]
    weights = targets.to_dict()
    units, cash, paid = 0., BASE, 0.
    nav = []
    end = p.index[-1]
    for date, price in p.items():
        stock = units * price
        if date == end or date in weights:
            w = 0. if date == end else weights[date]
            gap = w * (cash + stock) - stock
            trade = gap / (1 + w * fee * np.sign(gap))
            charge = fee * abs(trade)
            paid += charge
            cash -= trade + charge
            units = (stock + trade) / price
            if cash < -1e-8 or units < -1e-8:
                raise ValueError('leverage')
        nav.append(cash + units * price)
    return pd.Series(nav, index=p.index), paid


def summary(p, fee):
    targets = orders(p)
    curve = pd.DataFrame()
    fees = {}
    for model in NAMES:
        curve[model], fees[model] = simulate(p[model], targets[model], fee)
    # Split the initial budget once. No subsequent transfers between sleeves.
    curve['mix'] = curve.mean(axis=1)
    fees['mix'] = sum(fees.values()) / 2
    changes = curve.pct_change(fill_method=None).iloc[1:]
    both = (changes[NAMES] < 0).all(axis=1)
    years = (curve.index[-1] - curve.index[0]).days / 365.2425
    for model, x in curve.items():
        yield dict(model=model, start=x.index[0].date(), end=x.index[-1].date(),
                   intervals=len(changes), end_usd=x.iloc[-1], overlay_cost_usd=fees[model],
                   cagr_pct=100 * ((x.iloc[-1] / BASE) ** (1 / years) - 1),
                   dd_pct=100 * (1 - x / x.cummax().clip(lower=BASE)).max(),
                   vol_pct=100 * changes[model].std(ddof=1) * np.sqrt(252),
                   loss_days=int((changes[model] < 0).sum()), common_loss_days=int(both.sum()),
                   worst_day_pct=100 * changes[model].min(),
                   daily_corr=changes.RE81.corr(changes.RE134))


def run():
    path = Path('daily.csv.gz')
    if hashlib.sha256(path.read_bytes()).hexdigest() != DIGEST:
        raise ValueError('unknown TS61 file')
    df = pd.read_csv(path, parse_dates=['date'])
    rows = []
    for (era, cost, lag), g in df.groupby(['era', 'cost', 'lag']):
        prices = g.set_index('date')[NAMES]
        for row in summary(prices, {'base': .001, 'stress': .0025}[cost]):
            rows.append(dict(era=era, cost=cost, lag=lag, **row))
    pd.DataFrame(rows).to_csv('re_result.csv', index=False, float_format='%.8f')


if __name__ == '__main__':
    run()
