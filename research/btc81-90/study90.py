"""BTC81–90. Reuse the BTC71 sample and execution conventions."""
import os
from pathlib import Path
import numpy as np
import pandas as pd
from fetch import get, source, COINS
from breakout import rank_at_15
from intraday import leg
from lead import signals

ROOT=Path(__file__).resolve().parent
SOURCES={2024:(ROOT,'sources90.txt'),2025:(ROOT.parent/'btc02-10','sources.txt'),
         2026:(ROOT.parent/'btc71-80','sources80.txt')}


def load(year,s,k):
    folder,manifest=SOURCES[year]
    pins=set((folder/manifest).read_text().splitlines())
    START=pd.Timestamp(year,1,1)
    END=pd.Timestamp(2026,12,1) if year==2026 else pd.Timestamp(year+1,1,1)
    GRID=pd.date_range(START,END,freq='5min',inclusive='left')
    months=([f'{year-1}-12'] if s=='BTC' else [])+[
        f'{year}-{i:02}' for i in range(1,12 if year==2026 else 13)]
    tables=[]
    for m in months:
        u=source(s,k,m)
        path,h=get(u)
        if h+' '+u not in pins:
            raise ValueError('revision '+u)
        tables.append(pd.read_csv(path))
    x=pd.concat(tables,ignore_index=True)
    if k=='fundingRate':
        raw=pd.to_datetime(x.calc_time,unit='ms')
        x.index=raw.dt.round('h')
        if ((raw-x.index).abs().max()>pd.Timedelta(minutes=1)
            or x.index[0]!=START or x.index[-1]+pd.Timedelta(hours=int(x.funding_interval_hours.iloc[-1]))<END
            or not x.index.is_unique or not x.index.is_monotonic_increasing
            or not np.isfinite(x.last_funding_rate).all()
            or not (x.index.to_series().diff().iloc[1:]==pd.to_timedelta(x.funding_interval_hours.iloc[1:],unit='h')).all()):
            raise ValueError('funding '+s)
        return x.last_funding_rate.reindex(GRID,fill_value=0)
    x.index=pd.to_datetime(x.open_time,unit='ms')
    ix=GRID if s!='BTC' else pd.date_range(pd.Timestamp(year-1,12,1),END,freq='5min',inclusive='left')
    q=x[['open','low','high','close']]
    if (not q.index.is_unique or not q.index.is_monotonic_increasing or not q.index.isin(ix).all()
        or not np.isfinite(q.values).all() or (q<=0).any().any()
        or (q.low>q.min(axis=1)).any() or (q.high<q.max(axis=1)).any()):
        raise ValueError('candles '+s+k)
    if len(q)!=len(ix):
        print('Missing',s,k,len(ix)-len(q))
    if k=='klines':
        q=q.assign(volume=x.volume,quote=x.quote_volume,buy=x.taker_buy_quote_volume)
    return q.reindex(ix)


def confirm(side,threshold,price,quote,buy):
    if (side not in (-1,1) or not np.isfinite([threshold,price,quote,buy]).all()
        or min(threshold,price,quote)<=0 or not 0<=buy<=quote):
        raise ValueError('bad flow')
    return side*(price-threshold)>0 and side*(2*buy-quote)>0


def exit_index(returns):
    peak=0.
    for i in range(1,len(returns)):
        peak=max(peak,returns[i])
        if peak>0 and returns[i]<=peak/2:
            return min(i+1,len(returns)-1)
    return len(returns)-1


def payoff(side,bp,px,m,f):
    price=px.open.to_numpy()
    carry=(m.open*f).to_numpy()
    carry[0]=0
    carry=carry.cumsum()
    fee=bp/10000
    path=3*(side*(price-price[0]-carry)-fee*(price+price[0]))/price[0]
    early=exit_index(path)
    worst=(m.low if side==1 else m.high).to_numpy()
    def settle(j):
        if not px.volume.iloc[j]>0:
            raise ValueError('no execution volume')
        adverse=np.r_[worst[:j],m.open.iloc[j]]
        return leg(side,3,fee,price[0],price[j],adverse,carry[:j+1])
    hold,hit=settle(len(px)-1)
    trail,stop=settle(early)
    return hold,trail,hit,stop,int(early<len(px)-1 and not stop)


def annual(y):
    folder,_=SOURCES[y]
    os.chdir(folder)
    try:
        btc=load(y,'BTC','klines')
        bars={s:load(y,s,'klines') for s in COINS[1:]}
        marks={s:load(y,s,'markPriceKlines') for s in bars}
        rates={s:load(y,s,'fundingRate') for s in bars}
    finally:
        os.chdir(ROOT)
    opening=pd.DataFrame({s:x.open for s,x in bars.items()})
    opening['BTC']=btc.open.reindex(opening.index)
    daily=btc.open.iloc[::288]
    log,rows=[],[]
    for i,side in signals(np.r_[daily,daily.iloc[-1]],31,len(daily)-4):
        t=daily.index[i]
        start=t+pd.Timedelta(minutes=20)
        end=start+pd.Timedelta(hours=72)
        pre=daily.iloc[i-20:i]
        threshold=pre.max() if side==1 else pre.min()
        flow=btc.loc[t:].iloc[:3]
        quote,buy=flow.quote.sum(skipna=False),flow.buy.sum(skipna=False)
        last=btc.open.at[t+pd.Timedelta(minutes=15)]
        ok=int(confirm(side,threshold,last,quote,buy))
        key=dict(date=str(t.date()),side=side,confirmed=ok)
        event=dict(**key,threshold=threshold,btc15=last,taker_ratio=buy/quote,
                   outside=int(side*(last-threshold)>0),
                   failed72=int(side*(btc.open.at[t+pd.Timedelta(hours=72)]-threshold)<=0),
                   reason='observed')
        log.append(event)
        if (opening.loc[t:end].isna().any().any() or any(
            marks[s].loc[start:end].isna().any().any() or
            not (bars[s].volume.loc[[start,end]]>0).all() for s in bars)):
            event['reason']='gap_or_volume'
            continue
        rank=rank_at_15(opening.loc[t:start],side)
        event['top3']=','.join(rank.index[3:])
        for bp in (11,22):
            a=np.array([payoff(side,bp,bars[s].loc[start:end],marks[s].loc[start:end],
                               rates[s].loc[start:end]) for s in rank.index])
            rows.append(dict(**key,bp=bp,hold=a[3:,0].mean(),trail=a[3:,1].mean(),
                             lag=a[:3,0].mean(),hits=int(a[3:,2].sum()),
                             trail_hits=int(a[3:,3].sum()),early=int(a[3:,4].sum())))
    return log,rows


def pct(r):
    return 100*((1+.01*r).prod()-1)


def report(events,df):
    stats=[]
    for (year,bp),z in df.groupby([df.date.str[:4],'bp']):
        for side in [0,1,-1]:
            x=z if not side else z[z.side==side]
            y=x[x.confirmed==1]
            stats.append(dict(year=year,bp=bp,side=side,n=len(x),passed=len(y),
                hold=pct(x.hold),confirmed=pct(y.hold),delta=pct(y.hold)-pct(x.hold),
                lag=pct(x.lag),trail=pct(x.trail),early=x.early.sum(),
                hold_hits=x.hits.sum(),trail_hits=x.trail_hits.sum(),
                confirmed_without_best=pct(y.hold.drop(y.hold.idxmax())) if len(y) else None))
    result=pd.DataFrame(stats)
    result.to_csv('comparison.csv',index=False,float_format='%.10g')
    e=events[events.reason=='observed']
    e.groupby([e.date.str[:4].rename('year'),'confirmed']).failed72.agg(['sum','size','mean']).to_csv('failure.csv')
    print(result.query('side==0').to_string(index=False))


if __name__=='__main__':
    logs,rows=[],[]
    for y in (2025,2026,2024):
        a,b=annual(y)
        print(y,len(a),len(b)//2,flush=True)
        logs+=a
        rows+=b
    events=pd.DataFrame(logs).sort_values('date')
    df=pd.DataFrame(rows).sort_values(['date','bp'])
    events.to_csv('events90.csv',index=False)
    df.to_csv('portfolios.csv',index=False,float_format='%.15g')
    report(events,df)
