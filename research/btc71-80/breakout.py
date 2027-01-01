"""BTC71–80. Run inside btc71-80. Separate reference and transfer windows."""
import os
from pathlib import Path
import numpy as np
import pandas as pd
import intraday
from lead import signals
from sources import get, source, urls, COINS

ROOT=Path(__file__).resolve().parent
GRID=pd.date_range('2026-01-01','2026-12-01',freq='5min',inclusive='left')
START=GRID[0]
END=GRID[-1]+pd.Timedelta(minutes=5)


def load80(s,k):
    pins=set(Path('sources80.txt').read_text().splitlines())
    months=(['2025-12'] if s=='BTC' else [])+['2026-%02d'%i for i in range(1,12)]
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
    ix=GRID if s!='BTC' else pd.date_range('2025-12-01',END,freq='5min',inclusive='left')
    q=x[['open','low','high','close']]
    if (not q.index.is_unique or not q.index.is_monotonic_increasing or not q.index.isin(ix).all()
        or not np.isfinite(q.values).all() or (q<=0).any().any()
        or (q.low>q.min(axis=1)).any() or (q.high<q.max(axis=1)).any()):
        raise ValueError('candles '+s+k)
    if len(q)!=len(ix):
        print('Missing',s,k,len(ix)-len(q))
    if k=='klines':
        q=q.assign(volume=x.volume)
    return q.reindex(ix)


def rank_at_15(prices,side):
    signed=side*(prices.iloc[3]/prices.iloc[0]-1)
    return (signed.drop('BTC')-signed.BTC).sort_values(kind='stable')


def transfer():
    if set(urls())!={l.split()[1] for l in Path('sources80.txt').read_text().splitlines()}:
        raise ValueError('sources')
    btc=load80('BTC','klines')
    daily=btc.open.iloc[::288]
    dates=signals(np.r_[daily,daily.iloc[-1]],31,len(daily)-4)
    bars={s:load80(s,'klines') for s in COINS[1:]}
    marks={s:load80(s,'markPriceKlines') for s in bars}
    funds={s:load80(s,'fundingRate') for s in bars}
    op=pd.DataFrame({s:b.open for s,b in bars.items()})
    op['BTC']=btc.open.reindex(GRID)
    records=[]
    audit=[]
    for i,side in dates:
        t=daily.index[i]
        start=t+pd.Timedelta(minutes=20)
        end=start+pd.Timedelta(hours=72)
        prev=daily.iloc[i-20:i]
        threshold=prev.max() if side==1 else prev.min()
        info=dict(date=str(t.date()),side=side,threshold=threshold,btc0=daily.iloc[i],
                  btc15=op.BTC.loc[t+pd.Timedelta(minutes=15)])
        audit.append(info)
        missing=[s for s in bars if marks[s].loc[start:end].isna().any().any()
                 or bars[s].loc[[start,end],'volume'].isna().any()
                 or (bars[s].loc[[start,end],'volume']<=0).any()]
        if missing or op.loc[t:end].isna().any().any():
            info['reason']='gap/volume '+','.join(missing)
            continue
        info['reason']='observed'
        info['back_inside']=int(side*(info['btc15']-threshold)<=0)
        for j,(s,gap) in enumerate(rank_at_15(op.loc[t:start],side).items()):
            m=marks[s].loc[start:end]
            carry=(funds[s].loc[start:end]*m.open).to_numpy()
            carry[0]=0
            carry=carry.cumsum()
            path=np.r_[(m.low if side==1 else m.high).iloc[:-1],m.open.iloc[-1]]
            a,b=op.loc[start,s],op.loc[end,s]
            for lev in (3,5,10):
                for bp in (11,22):
                    pnl,hit=intraday.leg(side,lev,bp/10000,a,b,path,carry)
                    records.append(dict(date=info['date'],side=side,symbol=s,
                        group='lag' if j<3 else 'strong',lev=lev,bp=bp,pnl=pnl,hit=hit,
                        gap=gap,entry=a,exit=b,funding=side*carry[-1]/a,year=2026))
    pd.DataFrame(audit).to_csv('events.csv',index=False)
    return pd.DataFrame(records)


def history():
    os.chdir(ROOT.parent/'btc02-10')
    try:
        r,d=intraday.study(*intraday.panel())
        keys=['date','side','minutes','symbol','group']
        a=r[r.minutes==15].merge(d,on=keys,validate='many_to_one')
        a['year']=2025
        a['date']=a.date.astype(str)
        return a.drop(columns=['follow','minutes'])
    finally:
        os.chdir(ROOT)


def compare(x):
    base=x.query('lev==3 and bp==11')
    by=base.groupby(['date','side','group']).pnl.mean().unstack()
    diff=(by.lag-by.strong).to_numpy()
    rng=np.random.default_rng(3554)
    ci=np.quantile(rng.choice(diff,(10000,len(diff))).mean(axis=1),[.025,.975])
    print('paired difference margin pp',100*diff.mean(),100*ci)
    out=[]
    for (lev,bp),z in x.groupby(['lev','bp']):
        for name,f in [('all',z),*z.groupby('group')]:
            for side,g in [(0,f),*f.groupby('side')]:
                events=g.groupby('date').pnl.mean()
                out.append(dict(lev=lev,bp=bp,basket=name,side=side,n=len(events),
                    mean_margin_pct=100*events.mean(),wins=int((events>0).sum()),
                    hits=int(g.hit.sum()),account_pct=100*((1+.01*events).prod()-1)))
    pd.DataFrame(out).to_csv('results80.csv',index=False,float_format='%.10g')
    return by


if __name__=='__main__':
    new=transfer()
    print(compare(new))
    pd.concat([history(),new],ignore_index=True).to_csv('legs.csv',index=False,float_format='%.15g')
