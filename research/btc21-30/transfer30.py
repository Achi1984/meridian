"""BTC21–30, historical transfer check only. See #3520."""
from pathlib import Path
import numpy as np
import pandas as pd
from archive30 import series, get
from follow import metrics, quarter


def load(year,symbol,kind):
    pins=set(Path('pins.txt').read_text().splitlines())
    frames=[]
    for url in series(year,symbol,kind):
        path,h=get(url)
        if h+' '+url not in pins:
            raise ValueError(url)
        frames.append(pd.read_csv(path))
    df=pd.concat(frames,ignore_index=True)
    end=pd.Timestamp(year,12,1)
    if kind=='fundingRate':
        raw=pd.to_datetime(df.calc_time,unit='ms')
        df.index=raw.dt.round('h')
        if ((raw-raw.dt.round('h')).abs().max()>pd.Timedelta(minutes=1)
            or not df.index.is_unique or not df.index.is_monotonic_increasing
            or df.index[0]!=pd.Timestamp(year,1,1)
            or df.index[-1]+pd.Timedelta(hours=int(df.funding_interval_hours.iloc[-1]))<end
            or not np.isfinite(df.last_funding_rate).all()
            or not (df.index.to_series().diff().iloc[1:]==
                    pd.to_timedelta(df.funding_interval_hours.iloc[1:],unit='h')).all()):
            raise ValueError(f'funding coverage {year} {symbol}')
        return df.last_funding_rate
    start=(pd.Timestamp(year,1,1) if kind=='1m' else
           pd.Timestamp(year-1,11 if symbol=='BTC' else 12,1))
    df.index=pd.to_datetime(df.open_time,unit='ms')
    expect=pd.date_range(start,end,freq=kind.replace('m','min'),inclusive='left')
    q=df[['open','high','low','close','volume']]
    if (not q.index.equals(expect) or not np.isfinite(q.values).all() or
        (q.low<=0).any() or (q.volume<0).any() or
        (q.low>q[['open','close']].min(axis=1)).any() or
        (q.high<q[['open','close']].max(axis=1)).any()):
        raise ValueError(f'candle coverage {year} {symbol} {kind}')
    return q


def regime(daily,start):
    window=daily.shift().rolling(20)
    flag=(daily>window.max()).astype(int)-(daily<window.min()).astype(int)
    return flag.loc[start:].replace(0,np.nan).ffill().fillna(0).astype(int)


def slots(bars,start,hold):
    b=bars.shift(1)
    test=((b.high>=1.02*bars.open.shift(4)) & (b.close<b.open)
          & (b.close<=.995*b.high) & (b.volume>=1.5*b.volume.shift().rolling(96).median()))
    chosen=[]
    n=hold//15
    for j in np.flatnonzero(test):
        if bars.index[j]>=start and j+n+2<len(bars) and (not chosen or j>=chosen[-1]+n):
            chosen.append(j)
    return bars.index[chosen]


def ledger(at,flags,hold,op,rates,minute=None):
    labels=flags.reindex(at-pd.Timedelta('1ns'),method='ffill')
    if labels.isna().any():
        raise ValueError('missing regime')
    d=pd.DataFrame(dict(time=at,state=labels.values))
    carry=(rates*op.loc[rates.index]).cumsum()
    for lag in ([0,1,30] if minute is not None else [0,30]):
        entry=at+pd.Timedelta(minutes=lag)
        exit=entry+pd.Timedelta(minutes=hold)
        p=minute if lag==1 else op
        buy=p.loc[entry].values
        sale=p.loc[exit].values
        delta=carry.reindex(exit,method='ffill').values-carry.reindex(entry,method='ffill').values
        if not np.isfinite(delta).all():
            raise ValueError('funding alignment')
        for bp in (7,14):
            d[f'r{lag}_{bp}']=(sale-buy-delta-(sale+buy)*bp/10000)/buy
    return d


def kelly(t,r,hold):
    w=np.zeros(len(t))
    count=0
    for i,stamp in enumerate(t):
        prior=r[t+np.timedelta64(hold,'m')<stamp]
        n=len(prior)
        if n>=30:
            count+=1
            w[i]=quarter(prior)*n/(n+30)
    return w,count


def evaluate(d,year,symbol,hold):
    rows=[]
    for col in d.columns[2:]:
        lag,bp=map(int,col[1:].split('_'))
        for label,sample in [('all',d),('up',d[d.state==1])]:
            r=sample[col].to_numpy()
            if not len(r):
                raise ValueError('no observations')
            month=(sample.time+pd.Timedelta(minutes=lag)).dt.month.to_numpy()
            monthly={m:metrics(r[month==m])['pct'] for m in sorted(set(month))}
            best=max(monthly,key=monthly.get)
            w,n=kelly(sample.time.to_numpy(),r,hold)
            rows.append(dict(year=year,coin=symbol,hold=hold,delay=lag,bp=bp,arm=label,
                        trades=len(r),**metrics(r),best_month=best,best_pct=monthly[best],
                        without_best_pct=metrics(r[month!=best])['pct'],
                        without_largest_trade=metrics(np.delete(r,r.argmax()))['pct'],
                        months=len(monthly),positive_months=sum(v>0 for v in monthly.values()),
                        matched_all_pct=metrics(d[col].to_numpy()*len(r)/len(d))['pct'],
                        kelly_ready=n,kelly_used=int((w>0).sum()),kelly_pct=metrics(w*r)['pct'],
                        kelly_dd=metrics(w*r)['dd'],constant_pct=metrics(w.mean()*r)['pct']))
    return rows


def verify(d):
    ref=pd.read_csv('../btc11-20/algo.csv',parse_dates=['time'])
    pd.testing.assert_frame_equal(d,ref[d.columns],atol=1e-11,rtol=0)


def study():
    results=[]
    for year in (2024,2026):
        btc=load(year,'BTC','5m').open.iloc[::288]
        flags=regime(btc,pd.Timestamp(year-1,12,1))
        for symbol in ('ALGO','ICP'):
            bars=load(year,symbol,'5m').resample('15min').agg(dict(
                open='first',high='max',low='min',close='last',volume='sum'))
            rates=load(year,symbol,'fundingRate')
            minute=None
            if (year,symbol)==(2024,'ALGO'):
                one=load(year,symbol,'1m')
                minute=one.open
                active=one.iloc[::15].query('volume>0')
                np.testing.assert_array_equal(active.open.values,bars.open.loc[active.index].values)
            for hold in (120,240):
                at=slots(bars,pd.Timestamp(year,1,1),hold)
                valid=bars.volume.shift(1).rolling(97).min().loc[at]>0
                print('discarded invalid history',list(at[~valid]))
                at=at[valid]
                for lag in (0,30,hold,hold+30):
                    if (bars.volume.loc[at+pd.Timedelta(minutes=lag)]<=0).any():
                        raise ValueError('no execution bar')
                if minute is not None and hold==120:
                    for lag in (0,1,30,120,121,150):
                        if (one.volume.loc[at+pd.Timedelta(minutes=lag)]<=0).any():
                            raise ValueError('no trades in execution minute')
                d=ledger(at,flags,hold,bars.open,rates,minute if hold==120 else None)
                if (year,symbol,hold)==(2026,'ALGO',120):
                    verify(d)
                print(year,symbol,hold,len(d),d.state.value_counts().to_dict(),flush=True)
                results.extend(evaluate(d,year,symbol,hold))
    return pd.DataFrame(results)


if __name__=='__main__':
    study().to_csv('transfer.csv',index=False,float_format='%.9g')
