"""SA61–65. Existing RE134/RE81 model NAVs versus unchanged passive controls.

Both model NAVs already include their internal charges. Only the additional
overlay costs appear in overlay_cost_usd. Half RE81 means exactly USD 500
including its entry costs, plus USD 500 untouched, not rebalanced to 50%.
"""
from hashlib import sha256
from pathlib import Path
import numpy as np
import pandas as pd
from sa_re import BASE, DIGEST, NAMES, orders, simulate

FEES = {'base': .001, 'stress': .0025}
STATIC = {'RE81_full': 1., 'RE81_half': .5, 'cash': 0.}


def hold(prices, fraction, fee):
    """Allocate once at the common start and sell at the common end."""
    if (len(prices) < 2 or not (0 <= fraction <= 1 and 0 <= fee < 1)
            or not np.isfinite(prices).all() or (prices <= 0).any()):
        raise ValueError('invalid allocation, fee or prices')
    invested = BASE * fraction / (1 + fee)
    marked = invested * (prices / prices.iloc[0])
    sale_fee = marked.iloc[-1] * fee
    curve = BASE * (1 - fraction) + marked
    curve.iloc[-1] -= sale_fee
    return curve, fee * invested + sale_fee


def metrics(name, curve, fees):
    years = (curve.index[-1] - curve.index[0]).days / 365.2425
    # Match SA11–15. Day statistics start after entry, including final exit.
    daily = curve.pct_change(fill_method=None).iloc[1:]
    return dict(model=name, start=curve.index[0].date(), end=curve.index[-1].date(),
                intervals=len(daily), end_usd=curve.iloc[-1], overlay_cost_usd=fees,
                cagr_pct=100 * ((curve.iloc[-1] / BASE) ** (1 / years) - 1),
                dd_pct=100 * (1 - curve / curve.cummax().clip(lower=BASE)).max(),
                vol_pct=100 * daily.std(ddof=1) * np.sqrt(252),
                worst_day_pct=100 * daily.min())


def report():
    path = Path('daily.csv.gz')
    if sha256(path.read_bytes()).hexdigest() != DIGEST:
        raise ValueError('unexpected TS61 snapshot')
    rows = []
    data = pd.read_csv(path, parse_dates=['date'])
    for (era, cost, lag), raw in data.groupby(['era', 'cost', 'lag']):
        prices = raw.set_index('date')[NAMES]
        targets = orders(prices)
        common = prices.RE81.loc[targets.index[0]:]
        case = dict(era=era, cost=cost, lag=lag)
        fee = FEES[cost]
        for name in NAMES:
            curve, paid = simulate(prices[name], targets[name], fee)
            rows.append(dict(**case, **metrics(name, curve, paid)))
        for name, fraction in STATIC.items():
            curve, paid = hold(common, fraction, fee)
            rows.append(dict(**case, **metrics(name, curve, paid)))
    return pd.DataFrame(rows)


if __name__ == '__main__':
    report().to_csv('passive.csv', index=False, float_format='%.8f')
