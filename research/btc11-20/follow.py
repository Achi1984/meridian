"""BTC11–20. Predeclared follow-up #3513. No orders."""
from pathlib import Path
import numpy as np
import pandas as pd
from fetch import COINS, source, get
from lead import signals, quarter

YEAR=pd.date_range('2026-01-01','2026-12-01',freq='5min',inclusive='left')
HOLD=72*12


def load(symbol,kind):
    months=['2026-%02d'%i for i in range(1,12)]
    if symbol=='BTC':
        months[:0]=['2025-11','2025-12']
    if symbol=='ALGO' and kind=='klines':
        months.insert(0,'2025-12')
    frames=[]
    for month in months:
        u=source(symbol,kind,month)
        file,digest=get(u)
        if digest+' '+u not in Path('pins.txt').read_text().splitlines():
            raise ValueError(u)
        frames.append(pd.read_csv(file))
    if kind=='markPriceKlines':
        from gap import extra
        file,pin=extra(symbol)
        if pin not in Path('gap_pins.txt').read_text().splitlines():
            raise ValueError(pin)
        frames.append(pd.read_csv(file))
    z=pd.concat(frames,ignore_index=True).sort_values("calc_time" if kind=="fundingRate" else "open_time")
    if kind=='fundingRate':
        t=pd.to_datetime(z.calc_time,unit='ms')
        z.index=t.dt.round('h')
        if ((t-t.dt.round('h')).abs()>pd.Timedelta(minutes=1)).any():
            raise ValueError('funding alignment')
        if (not z.index.is_unique or z.index[0]!=YEAR[0] or
            not np.isfinite(z.last_funding_rate).all() or
            not (z.index.to_series().diff().iloc[1:]==pd.to_timedelta(z.funding_interval_hours.iloc[1:],unit='h')).all()
            or z.index[-1]+pd.Timedelta(hours=int(z.funding_interval_hours.iloc[-1]))<YEAR[-1]):
            raise ValueError('funding gap '+symbol)
        return z.last_funding_rate.reindex(YEAR,fill_value=0)
    z.index=pd.to_datetime(z.open_time,unit='ms')
    expect=pd.date_range(months[0]+'-01',YEAR[-1],freq='5min')
    volume=z.volume
    z=z[['open','low','high','close']]
    if (not z.index.equals(expect) or not np.isfinite(z.values).all() or (z<=0).any().any()
        or (z.low>z.min(axis=1)).any() or (z.high<z.max(axis=1)).any()):
        raise ValueError('bars '+symbol+kind)
    if kind=='klines':
        z['volume']=volume
    return z

from intraday import study, report

def states(daily):
    previous=daily.shift().rolling(20)
    up=daily>previous.max()
    down=daily<previous.min()
    event=up.astype(int)-down.astype(int)
    return event.loc['2025-12':].replace(0,np.nan).ffill().fillna(0).astype(int)


def entries(bars,first,last):
    b=bars.shift()
    ok=((b.high>=1.02*bars.open.shift(4)) & (b.close<b.open)
        & (b.close<=.995*b.high) & (b.volume>=1.5*b.volume.shift().rolling(96).median()))
    result=[]
    for i in np.flatnonzero(ok):
        if first<=i<=last and (not result or i>=result[-1]+8):
            result.append(int(i))
    return result


def setup():
    btc=load('BTC','klines').open.iloc[::288]
    bars=load('ALGO','klines').resample('15min').agg(dict(open='first',high='max',
                                                          low='min',close='last',volume='sum'))
    if (bars.volume<=0).any() or not np.isfinite(bars.values).all():
        raise ValueError('volume')
    first=bars.index.get_loc(YEAR[0])
    last=len(bars)-11
    return btc,bars,first,last


def ledger(btc,bars,first,last):
    idx=entries(bars,first,last)
    at=bars.index[idx]
    # At exactly 00:00 the new BTC open is not known in advance.
    status=states(btc).reindex(at-pd.Timedelta('1ns'),method='ffill')
    rate=load('ALGO','fundingRate')
    paid=rate*bars.open.reindex(rate.index)
    if paid[rate!=0].isna().any():
        raise ValueError('unmatched funding')
    acc=paid.fillna(0).cumsum()
    d=pd.DataFrame(dict(time=at,state=status.values))
    for lag in (0,30):
        i=np.array(idx,dtype=int)+lag//15
        a,b=bars.open.iloc[i].values,bars.open.iloc[i+8].values
        f=acc.loc[bars.index[i+8]].values-acc.loc[bars.index[i]].values
        d['in'+str(lag)],d['out'+str(lag)],d['fund'+str(lag)]=a,b,f
        for bp in (7,14):
            d[f'r{lag}_{bp}']=(b-a-f-bp/10000*(a+b))/a
    return d


def metrics(x):
    path=np.r_[1.,np.cumprod(1+x)]
    return dict(pct=100*(path[-1]-1),dd=100*max(1-path/np.maximum.accumulate(path)),
                pnl1000=1000*x.sum(),wins=int((x>0).sum()))


def size(x,t,mask):
    weights=np.zeros(len(t))
    counts=np.zeros(len(t),dtype=int)
    for i in range(len(t)):
        old=mask & (t+np.timedelta64(120,'m')<t[i])
        n=int(old.sum())
        counts[i]=n
        if n>=30 and mask[i]:
            weights[i]=quarter(x[old])*n/(n+30)
    return weights,counts


def score(d):
    rows=[]
    for lag in (0,30):
        for bp in (7,14):
            x=d[f'r{lag}_{bp}'].to_numpy()
            t=d.time.to_numpy()
            yes=d.state.to_numpy()==1
            base=np.ones(len(d),bool)
            for name,mask in [('all',base),('up',yes),('skipped',~yes)]:
                w,n=size(x,t,mask)
                rows.append(dict(delay=lag,bp=bp,arm=name,trades=int(mask.sum()),
                    **metrics(x*mask),kelly_ready=int(((n>=30)&mask).sum()),kelly_active=int((w>0).sum()),
                    kelly_pct=metrics(x*w)['pct'],kelly_dd=metrics(x*w)['dd'],
                    matched_pct=metrics(x*mask*w.sum()/max(1,mask.sum()))['pct']))
            rows.append(dict(delay=lag,bp=bp,arm='equal_mean_posthoc',trades=len(x),
                             **metrics(x*yes.mean())))
    return pd.DataFrame(rows)


def long_test():
    btc=load('BTC','klines').open
    daily=btc.iloc[::288]
    start=daily.index.get_loc(YEAR[0])
    sig=signals(np.r_[daily,daily.iloc[-1]],start,len(daily)-4)
    dates=[(daily.index[i],side) for i,side in sig if side==1]
    op={'BTC':btc.loc[YEAR]}
    mark,fund={},{}
    for s in COINS[1:]:
        op[s]=load(s,'klines').loc[YEAR,'open']
        mark[s]=load(s,'markPriceKlines')
        fund[s]=load(s,'fundingRate')
    t,_=study(dates,pd.DataFrame(op),mark,pd.DataFrame(fund))
    t['group']=np.nan
    # Pool only the six instruments, no subgroup or winner selection.
    return t


if __name__=='__main__':
    d=ledger(*setup())
    d.to_csv('algo.csv',index=False,float_format='%.12g')
    score(d).to_csv('score.csv',index=False,float_format='%.9g')
    t=long_test()
    g=t.groupby(['date','minutes','lev','bp']).agg(pnl=('pnl','mean'),hits=('hit','sum')).reset_index()
    g.to_csv('long_trades.csv',index=False,float_format='%.9g')
    out=report(t).drop_duplicates()
    out.loc[out.side=='both','side']='long'
    out[out.side=='long'].to_csv('long.csv',index=False,float_format='%.9g')
