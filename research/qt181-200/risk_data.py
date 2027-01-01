"""QT191. Verified USD-M inputs for the one-minute replay."""
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import numpy as np
import pandas as pd
from fetch import source, get

START=pd.Timestamp('2026-01-01')
END=pd.Timestamp('2026-12-01')
COINS=('ALGO','ICP')


def series(coin,kind):
    months=[f'2026-{m:02d}' for m in range(1,12)]
    if kind=='5m':
        months[:0]=['2025-11','2025-12'] if coin=='BTC' else ['2025-12']
    for month in months:
        if kind=='fundingRate':
            yield source(coin,kind,month)
        else:
            yield source(coin,'klines',month).replace('5m',kind)


def urls():
    yield from series('BTC','5m')
    for coin in COINS:
        for kind in ('5m','1m','fundingRate'):
            yield from series(coin,kind)


def download(url):
    path,digest=get(url)
    return path,digest+' '+url


def verify():
    with ThreadPoolExecutor(8) as pool:
        pairs=list(pool.map(download,urls()))
    if [v for _,v in pairs]!=Path('risk_pins.txt').read_text().splitlines():
        raise ValueError('revised source')
    return dict(zip(urls(),[p for p,_ in pairs],strict=True))


def load(files,coin,kind):
    df=pd.concat(pd.read_csv(files[u]) for u in series(coin,kind))
    if kind=='fundingRate':
        raw=pd.to_datetime(df.calc_time,unit='ms')
        df.index=raw.dt.round('h')
        if ((raw-raw.dt.round('h')).abs().max()>pd.Timedelta('1min')
            or not df.index.is_unique or not df.index.is_monotonic_increasing
            or df.index[0]!=START
            or df.index[-1]+pd.Timedelta(hours=int(df.funding_interval_hours.iloc[-1]))<END
            or not np.isfinite(df.last_funding_rate).all()
            or not (df.index.to_series().diff().iloc[1:]==
                    pd.to_timedelta(df.funding_interval_hours.iloc[1:],unit='h')).all()):
            raise ValueError(f'funding coverage {coin}')
        return df.last_funding_rate
    start=START if kind=='1m' else pd.Timestamp(2025,11 if coin=='BTC' else 12,1)
    df.index=pd.to_datetime(df.open_time,unit='ms')
    expect=pd.date_range(start,END,freq=kind.replace('m','min'),inclusive='left')
    q=df[['open','high','low','close','volume']]
    if (not q.index.equals(expect) or not np.isfinite(q.values).all() or
        (q.low<=0).any() or (q.volume<0).any() or
        (q.low>q[['open','close']].min(axis=1)).any() or
        (q.high<q[['open','close']].max(axis=1)).any()):
        raise ValueError(f'candle coverage {coin} {kind}')
    return q
