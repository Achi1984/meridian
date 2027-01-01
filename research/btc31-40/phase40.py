"""BTC31–40, transfer check only. See #3527."""
from pathlib import Path
import numpy as np
import pandas as pd
from archive30 import series, get
from follow import metrics
from archive40 import YEARS
from transfer30 import ledger, regime, slots, kelly


def load(year,symbol,kind):
    pins=set(Path('pins.txt').read_text().splitlines())
    frames=[]
    for url in series(year,symbol,kind):
        path,h=get(url)
        if h+' '+url not in pins:
            raise ValueError(url)
        # Binance 2021 candles have no header. Do not lose the first observation.
        if "-2021-" in url:
            fields="open_time open high low close volume close_time quote_volume count buy buyquote ignore".split()
            frames.append(pd.read_csv(path,header=None,names=fields))
        else:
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


def features(closes,signals):
    # At the scheduled signal we can use the completed previous UTC day.
    day=signals.normalize()-pd.Timedelta(days=1)
    rtn=closes.pct_change(30,fill_method=None)
    vol=closes.pct_change(fill_method=None).rolling(30).std(ddof=1)*np.sqrt(365)
    result=pd.DataFrame({'btc30':rtn.loc[day].values,'vol30':vol.loc[day].values})
    if not np.isfinite(result.to_numpy()).all():
        raise ValueError('incomplete previous month')
    return result


def annual(y):
    btc=load(y,'BTC','5m')
    flag=regime(btc.open.iloc[::288],pd.Timestamp(y-1,12,1))
    bars=load(y,'ALGO','5m').resample('15min').agg(dict(
            open='first',high='max',low='min',close='last',volume='sum'))
    rates=load(y,'ALGO','fundingRate')
    one=load(y,'ALGO','1m')
    active=one.iloc[::15].query('volume>0')
    badopen=active.index[active.open!=bars.open.loc[active.index]]
    if len(badopen) and list(badopen)!=[pd.Timestamp("2025-01-29 01:30")]:
        raise ValueError("unexpected archive disagreement")
    at=slots(bars,pd.Timestamp(y,1,1),120)
    prior=bars.volume.shift(1).rolling(97).min().loc[at]>0
    valid=prior.to_numpy().copy()
    for stamp in badopen:
        valid &= ~((at>stamp) & (at<=stamp+pd.Timedelta(minutes=97*15)))
    for lag in (1,121):
        valid &= one.volume.loc[at+pd.Timedelta(minutes=lag)].values>0
    dropped=list(at[~valid])
    if dropped:
        print('Unreliable history or execution volume, no backfilling',dropped)
    at=at[valid]
    d=ledger(at,flag,120,bars.open,rates,one.open)
    d=d[['time','state','r1_7','r1_14']]
    d[['btc30','vol30']]=features(btc.close.resample('1D').last(),at)
    return d,dropped


def summarize(d,y):
    results=[]
    by_phase=[]
    for bp in (7,14):
        col='r1_'+str(bp)
        for key,f in [('all',d),('up',d[d.state==1])]:
            r=f[col].to_numpy()
            w,n=kelly(f.time.to_numpy(),r,120)
            monthly={m:metrics(t[col].to_numpy())['pct'] for m,t in f.groupby(f.time.dt.month)}
            best=max(monthly,key=monthly.get)
            same=metrics(d[col].to_numpy()*len(r)/len(d))
            results.append(dict(year=y,bp=bp,arm=key,n=len(r),**metrics(r),
                matched_pct=same['pct'],matched_dd=same['dd'],best=best,best_pct=monthly[best],
                without_best_pct=metrics(r[f.time.dt.month!=best])['pct'],
                without_largest_trade=metrics(np.delete(r,r.argmax()))['pct'],
                kelly_ready=n,kelly_used=int((w>0).sum()),kelly_pct=metrics(w*r)['pct'],
                kelly_dd=metrics(w*r)['dd'],constant_pct=metrics(w.mean()*r)['pct']))
        # No re-entry or re-sorting. Partition realized observations, never gate trades.
        for (state,positive),f in d.groupby(['state',d.btc30>0]):
            r=f[col].to_numpy()
            by_phase.append(dict(year=y,bp=bp,btc20=state,btc30='positive' if positive else 'nonpositive',
                n=len(f),median_btc30_pct=100*f.btc30.median(),median_vol_pct=100*f.vol30.median(),
                avg_bp=1e4*r.mean(),median_bp=1e4*np.median(r),**metrics(r)))
    return results,by_phase


def reconcile(summary,d):
    old=pd.read_csv('../btc21-30/transfer.csv').query("year==2024 and coin=='ALGO' and hold==120 and delay==1")
    for x in old.itertuples():
        row=summary[(summary.year==2024)&(summary.arm==x.arm)&(summary.bp==x.bp)].iloc[0]
        np.testing.assert_allclose([row.n,row.pct,row.dd,row.kelly_pct,row.matched_pct],
                                   [x.trades,x.pct,x.dd,x.kelly_pct,x.matched_all_pct],rtol=1e-7,atol=1e-7)
    ref=pd.read_csv('../btc11-20/algo.csv',parse_dates=['time'])
    pd.testing.assert_frame_equal(d[['time','state']],ref[['time','state']])


if __name__=='__main__':
    rows,groups,dropped=[],[],[]
    for y in YEARS:
        d,bad=annual(y)
        dropped.extend(bad)
        r,g=summarize(d,y)
        rows+=r
        groups+=g
        print(y,len(d),len(bad),flush=True)
    summary=pd.DataFrame(rows)
    reconcile(summary,d)
    pd.DataFrame({'excluded_utc':dropped}).to_csv('excluded.csv',index=False)
    summary.to_csv('years.csv',index=False,float_format='%.10g')
    pd.DataFrame(groups).to_csv('phase.csv',index=False,float_format='%.10g')
