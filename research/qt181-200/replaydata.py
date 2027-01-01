from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from fetch import get,source
import numpy as np
import pandas as pd

def urls(year,kind):
    months=[f'{year}-{i:02}' for i in range(1,12)]
    if kind=='BTC':
        months[:0]=[f'{year-1}-11',f'{year-1}-12']
    if kind=='ALGO':
        months.insert(0,f'{year-1}-12')
    for month in months:
        if kind=='funding':
            yield source('ALGO','fundingRate',month)
        else:
            yield source(kind,'klines',month).replace('5m','1m' if kind=='ALGO' else '5m')

def pins():
    paths=[u for y in (2024,2026) for k in ('BTC','ALGO','funding') for u in urls(y,k)]
    with ThreadPoolExecutor(6) as pool:
        return [v[1]+' '+u for v,u in zip(pool.map(get,paths),paths)]

def load(year,kind):
    hashes=set(Path('replay_pins.txt').read_text().splitlines())
    frames=[]
    for url in urls(year,kind):
        path,h=get(url)
        if h+' '+url not in hashes:
            raise ValueError(url)
        frames.append(pd.read_csv(path))
    d=pd.concat(frames,ignore_index=True)
    end=pd.Timestamp(year,12,1)
    if kind=='funding':
        raw=pd.to_datetime(d.calc_time,unit='ms')
        d.index=raw.dt.round('h')
        if ((raw-raw.dt.round('h')).abs().max()>pd.Timedelta('1min') or not d.index.is_unique or
            d.index[0]!=pd.Timestamp(year,1,1) or not np.isfinite(d.last_funding_rate).all() or
            d.index[-1]+pd.Timedelta(hours=int(d.funding_interval_hours.iloc[-1]))<end or
            not (d.index.to_series().diff().iloc[1:]==pd.to_timedelta(d.funding_interval_hours.iloc[1:],unit='h')).all()):
            raise ValueError('funding gap')
        return d.last_funding_rate
    d.index=pd.to_datetime(d.open_time,unit='ms')
    btc=kind=='BTC'
    expect=pd.date_range(pd.Timestamp(year-1,11 if btc else 12,1),end,
                         inclusive='left',freq='5min' if btc else 'min')
    q=d[['open','high','low','close','volume']]
    if (not q.index.equals(expect) or not np.isfinite(q.values).all() or (q.volume<0).any()
        or (q.low<=0).any() or (q.low>q[['open','close']].min(axis=1)).any()
        or (q.high<q[['open','close']].max(axis=1)).any()):
        raise ValueError('bar coverage')
    return q

if __name__=='__main__':
    if pins()!=Path('replay_pins.txt').read_text().splitlines():
        raise ValueError('revised files')
