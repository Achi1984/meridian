"""Fixed BTC20 rules. No fitting."""
from pathlib import Path
import sys
import pandas as pd
import numpy as np
from sources import collect,urls
sys.path.insert(0,str(Path('../btc151-160').resolve()))
from passive160 import passive,net

def candles(files,months,symbol,bar,step):
    a=pd.concat(pd.read_csv(files[f'{symbol}-{bar}-{m}.zip']) for m in months)
    a.index=pd.to_datetime(a.open_time,unit='ms')
    ix=pd.date_range(months[0]+'-01',pd.Timestamp(months[-1]+'-01')+pd.offsets.MonthBegin(),freq=step,inclusive='left')
    if not ix.equals(a.index) or not np.isfinite(a[['open','close','high','low','volume']]).all().all() or a.low.min()<=0:
        raise ValueError('bad clock or prices')
    return a

def year(files,y):
    ms=[f'{y}-{m:02}' for m in range(1,12)]
    months=[f'{y-1}-12']+ms
    btc=candles(files,[f'{y-1}-11']+months,'BTCUSDT','1d','1D').open
    prev=btc.shift().rolling(20)
    state=(btc>prev.max()).astype(int)-(btc<prev.min()).astype(int)
    state=state.loc[months[0]:].replace(0,np.nan).ffill().fillna(0)
    a=candles(files,months,'ALGOUSDT','1m','1min')
    rate=pd.concat(pd.read_csv(files[f'ALGOUSDT-fundingRate-{m}.zip']) for m in ms)
    raw=pd.to_datetime(rate.calc_time,unit='ms')
    rate.index=raw.dt.round('h')
    if ((raw-rate.index).abs().max()>pd.Timedelta('1min') or rate.index[0]!=pd.Timestamp(ms[0]+'-01')
        or not (rate.index.to_series().diff().iloc[1:]==pd.to_timedelta(rate.funding_interval_hours.iloc[1:],unit='h')).all()
        or rate.index[-1]+pd.Timedelta(hours=int(rate.funding_interval_hours.iloc[-1]))<pd.Timestamp(f'{y}-12-01')
        or not np.isfinite(rate.last_funding_rate).all()):
        raise ValueError('funding')
    fund=(rate.last_funding_rate*a.open.loc[rate.index]).reindex(a.index,fill_value=0).cumsum()
    bars=a.resample('15min').agg(dict(open='first',high='max',close='last',volume='sum'))
    b=bars.shift()
    ok=((b.high>=1.02*bars.open.shift(4)) & (b.close<b.open) & (b.close<=.995*b.high)
        & (b.volume>=1.5*b.volume.shift().rolling(96).median()))
    free=pd.Timestamp(f'{y}-01-01')
    for s in bars.index[ok]:
        if s<free or s>bars.index[-11]:
            continue
        free=s+pd.Timedelta('120min')
        t=s+pd.Timedelta('1min')
        e=t+pd.Timedelta('120min')
        trend=int(state.asof(s-pd.Timedelta('1ns')))
        row=a.loc[t]
        if min(row.volume,a.volume.at[e])<=0:
            print('Excluded zero volume',t,row.volume,a.volume.at[e])
            continue
        lim=passive(1,row.open,row.low,row.high,.00001)
        for k in (1,2):
            def value(price,fee):
                return net(1,price,a.open.at[e],1000,1000*(fund.at[e]-fund.at[t])/price,fee*k,7*k)
            yield dict(start=t,state=trend,cost=k,opening=row.open,limit=lim,taker=value(row.open,7),maker=value(lim,2) if lim else 0)

def run(ref=None):
    files=collect(urls())
    events=pd.DataFrame(r for y in (2024,2025,2026) for r in year(files,y))
    totals=[]
    month=[]
    for (y,k),g in events.groupby([events.start.dt.year,'cost']):
        for filt,z in [('all',g),('up',g[g.state==1])]:
            key=dict(year=y,cost=k,regime=filt)
            missed=z[z.limit.isna()].taker
            totals.append(dict(**key,n=len(z),fills=z.limit.count(),direct=z.taker.sum(),maker=z.maker.sum(),
                missed=missed.clip(lower=0).sum(),avoided=-missed.clip(upper=0).sum(),
                ex3=z.maker.sum()-z.maker.nlargest(3).sum()))
            rows=list(zip(z.start.dt.month,z.maker))
            check=ref(rows) if ref else None
            for m in range(1,12):
                mask=z.start.dt.month==m
                a=z[mask]
                ex=z[~mask].maker.sum()
                if ref and abs(check[m]-ex)>1e-8:
                    raise ValueError('omission')
                month.append(dict(**key,month=m,n=len(a),fills=a.limit.count(),maker=a.maker.sum(),without=ex))
    if not ref:
        for name,d in [('signals',events),('months',month),('totals',totals)]:
            pd.DataFrame(d).to_csv(name+'.csv',index=False,float_format='%.12g')

if __name__=='__main__':
    run()
