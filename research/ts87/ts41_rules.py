import numpy as np
import pandas as pd

DAY = pd.Timedelta(days=1)
FEE, SLIP = .0006, .0005


def scores(returns):
    """90-day calibration, then seven non-overlapping observations."""
    if (len(returns) != 97 or returns.shape[1] < 12 or not returns.columns.is_unique
            or not {'BTC', 'ETH'} <= set(returns) or not np.isfinite(returns.values).all()
            or (returns <= -1).any().any()):
        raise ValueError('invalid return panel')
    alts = returns.drop(columns=['BTC', 'ETH']).sort_index(axis=1)
    result = {}
    for symbol, series in alts.items():
        others = alts.drop(columns=symbol).mean(axis=1)
        x = np.column_stack([np.ones(97), returns.BTC, returns.ETH, others])
        y = series.to_numpy()
        b, _, rank, sv = np.linalg.lstsq(x[:90], y[:90], rcond=None)
        if rank != 4 or sv[0] / sv[-1] > 1e8:
            raise ValueError('rank or conditioning')
        e = y - x @ b
        scale = np.linalg.norm(e[:90]) / np.sqrt(86)
        if scale <= 1e-12:
            raise ValueError('zero residual risk')
        result[symbol] = (e[90:].sum() / scale, y[90:].sum())
    return pd.DataFrame.from_dict(result, orient='index', columns=['residual', 'raw'])


def positions(s):
    ordered = s.sort_index().sort_values(kind='stable')
    if any(ordered.iloc[i] == ordered.iloc[i+1] for i in [1, -3]):
        raise ValueError('ambiguous selection boundary')
    return pd.Series([-.25, -.25, .25, .25], index=ordered.index[[0, 1, -2, -1]])


def settle(w, price_ratio, funding):
    """Funding per initial USD, positive paid by long. Flat before each rebalance."""
    if (not w.index.is_unique or w.abs().sum() > 1+1e-12
            or not np.isfinite(w).all() or not np.isfinite(price_ratio.loc[w.index]).all()
            or (price_ratio.loc[w.index] <= 0).any() or not np.isfinite(funding.loc[w.index]).all()):
        raise ValueError('incomplete settlement')
    ratio = price_ratio.loc[w.index]
    gross = w * (ratio - 1)
    paid = w * funding.loc[w.index]
    costs = w.abs() * (1 + ratio) * (FEE + SLIP)
    net = gross - paid - costs
    return dict(net=net.sum(), stress=(net-costs-paid.clip(lower=0)).sum(),
                long_net=net[w>0].sum(), short_net=net[w<0].sum(),
                gross=gross.sum(), funding_paid=paid.sum(), execution=costs.sum())


