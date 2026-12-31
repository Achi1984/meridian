"""TS06–10. Offline research only. All timestamps denote available UTC observations."""
import hashlib
from pathlib import Path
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


def evaluate(panel, first, last):
    """Explicit inclusive range of Mondays. Never silently drop a week."""
    a, b = [pd.Timestamp(t, tz='UTC') for t in (first, last)]
    if a > b or any(d.weekday() or d != d.normalize() for d in (a, b)):
        raise ValueError('expected Monday dates')
    p = panel.copy()
    p['date'] = pd.to_datetime(p.date, utc=True, errors='raise')
    if (p[['date','symbol']].isna().any().any() or (p.date != p.date.dt.normalize()).any()
            or p.duplicated(['date','symbol']).any() or not p.eligible.isin([0,1]).all()):
        raise ValueError('invalid timestamp, symbol or eligibility')
    prices, fund, eligible = [p.pivot(index='date', columns='symbol', values=k)
                              for k in ('price','funding_cash','eligible')]
    records = []
    for t in pd.date_range(a, b, freq='7D'):
        flags = eligible.loc[t]
        if flags.isna().any():
            raise ValueError('missing point-in-time membership')
        names = sorted(set(flags[flags == 1].index) | {'BTC','ETH'})
        window = prices.loc[pd.date_range(t-97*DAY, t), names]
        if not np.isfinite(window.values).all() or (window <= 0).any().any():
            raise ValueError('missing history')
        ranks = scores(window.pct_change(fill_method=None).iloc[1:])
        for model in ranks:
            w = positions(ranks[model])
            path = prices.loc[pd.date_range(t+DAY, t+8*DAY), w.index]
            flows = fund.loc[path.index[1:], w.index]
            if ((path <= 0).any().any() or not np.isfinite(path.values).all()
                    or not np.isfinite(flows.values).all()):
                raise ValueError('missing price or funding, including delistings')
            r = settle(w, path.iloc[-1]/path.iloc[0], flows.sum()/path.iloc[0])
            records.append(dict(model=model, entry=t+DAY, shorts=','.join(w.index[:2]),
                                longs=','.join(w.index[2:]), **r))
    return pd.DataFrame(records)


def summary(weekly):
    result = []
    for name, group in weekly.groupby('model'):
        g = group.sort_values('entry').reset_index(drop=True)
        if g.entry.duplicated().any() or not g.entry.diff().dropna().eq(7*DAY).all():
            raise ValueError('nonconsecutive weeks')
        if not np.isfinite(g[['net','stress','long_net','short_net']]).all().all():
            raise ValueError('invalid returns')
        if g[['net','stress']].min().min() <= -1:
            raise ValueError('capital exhausted')
        nav = np.r_[1000., 1000*(1+g.net).cumprod()]
        ex = g.net.drop(g.net.nlargest(5).index)
        result.append(dict(model=name, weeks=len(g), end_usd=nav[-1],
            stress_usd=1000*(1+g.stress).prod(),
            without_best5_usd=1000*(1+ex).prod() if len(ex) else None,
            long_usd=nav[:-1] @ g.long_net, short_usd=nav[:-1] @ g.short_net,
            weekly_drawdown=(nav/np.maximum.accumulate(nav)-1).min()))
    return pd.DataFrame(result).sort_values('end_usd', ascending=False)


if __name__ == '__main__':
    import sys
    source, first, last, target = sys.argv[1:]
    data = Path(source).read_bytes()
    import io
    weekly = evaluate(pd.read_csv(io.BytesIO(data), keep_default_na=False, na_values=['']), first, last)
    ranking = summary(weekly)
    from audit import compare
    comparison = compare(weekly)
    folder = Path(target)
    folder.mkdir(exist_ok=False)
    (folder/'input.sha256').write_text(hashlib.sha256(data).hexdigest()+'\n')
    weekly.to_csv(folder/'weeks.csv', index=False)
    ranking.to_csv(folder/'ranking.csv', index=False)
    comparison.to_csv(folder/'paired.csv', index=False)
    for year, block in weekly.groupby(weekly.entry.dt.year):
        summary(block).to_csv(folder/f'{year}.csv', index=False)
