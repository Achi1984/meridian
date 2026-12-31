"""Build the TS06 input from an externally audited, complete venue export."""
import pandas as pd
import numpy as np


def prepare(daily, events):
    """daily.date is the end of the preceding volume interval, and current open.
    Expected funding timestamps come independently from venue schedules.
    """
    bars = daily.copy()
    bars['date'] = pd.to_datetime(bars.date, utc=True, errors='raise')
    if (bars[['symbol','date']].isna().any().any() or bars.duplicated(['symbol','date']).any()
            or (bars.date != bars.date.dt.normalize()).any()
            or not bars.tradable.isin([0,1]).all()):
        raise ValueError('bad calendar')
    bars = bars.sort_values(['symbol','date']).reset_index(drop=True)
    calendar = pd.date_range(bars.date.min(), bars.date.max())
    if len(bars) != len(calendar)*bars.symbol.nunique():
        raise ValueError('need explicit prelisting and post-delisting flags')
    active = bars.tradable.eq(1)
    if (not np.isfinite(bars.loc[active,'price']).all() or (bars.loc[active,'price']<=0).any()):
        raise ValueError('bad open')
    bars.loc[~active,'price'] = np.nan
    full = active & active.groupby(bars.symbol).shift(1,fill_value=False)
    if (not np.isfinite(bars.loc[full,'quote_volume']).all()
            or (bars.loc[full,'quote_volume']<0).any()):
        raise ValueError('missing trailing volume')
    history = active.groupby(bars.symbol).transform(lambda x:x.rolling(98).sum())
    volume = bars.quote_volume.where(full).groupby(bars.symbol).transform(
        lambda x:x.rolling(30).median())
    bars['eligible'] = ((history == 98) & (volume >= 10_000_000)).astype(int)
    e = events.copy()
    e['time'] = pd.to_datetime(e.time,utc=True,errors='raise')
    if (e[['symbol','time']].isna().any().any() or e.duplicated(['symbol','time']).any()
            or not np.isfinite(e[['rate','mark']]).all().all() or (e.mark<=0).any()):
        raise ValueError('bad funding event')
    e['date'] = e.time.dt.ceil('D')
    e['cash'] = e.rate*e.mark
    grouped = e.groupby(['symbol','date']).cash.sum()
    keys = pd.MultiIndex.from_frame(bars[['symbol','date']])
    if len(grouped.index.difference(keys)):
        raise ValueError('unmapped funding')
    bars['funding_cash'] = grouped.reindex(keys).to_numpy()
    actual = e.groupby(['symbol','date']).time.apply(lambda x:tuple(sorted(x)))
    expected = bars.expected_utc.map(lambda s:tuple(sorted(pd.to_datetime(
        s.split('|'),utc=True))) if isinstance(s,str) and s else ())
    for i in bars.index[full]:
        if not expected[i] or actual.get(keys[i],()) != expected[i]:
            raise ValueError('funding schedule mismatch')
    return bars[['date','symbol','price','funding_cash','eligible']]
