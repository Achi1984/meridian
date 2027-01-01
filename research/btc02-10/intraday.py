"""BTC02–10. Fixed BTC01 events, 2025 follow-up. No orders."""
from pathlib import Path
import numpy as np
import pandas as pd
from fetch import COINS, source, get
from lead import signals, quarter

YEAR=pd.date_range('2025-01-01','2026-01-01',freq='5min',inclusive='left')
HOLD=72*12


def load(symbol,kind):
    months=['2025-%02d'%i for i in range(1,13)]
    if symbol=='BTC':
        months.insert(0,'2024-12')
    frames=[]
    for month in months:
        u=source(symbol,kind,month)
        file,digest=get(u)
        if digest+' '+u not in Path('sources.txt').read_text().splitlines():
            raise ValueError(u)
        frames.append(pd.read_csv(file))
    z=pd.concat(frames,ignore_index=True)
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
    expect=YEAR if symbol!='BTC' else pd.date_range('2024-12-01',YEAR[-1],freq='5min')
    z=z[['open','low','high','close']]
    if (not z.index.equals(expect) or not np.isfinite(z.values).all() or (z<=0).any().any()
        or (z.low>z.min(axis=1)).any() or (z.high<z.max(axis=1)).any()):
        raise ValueError('bars '+symbol+kind)
    return z


def panel():
    btc=load('BTC','klines').open
    daily=btc.iloc[::288]
    # Extend only for the BTC01 range guard. Last permitted signal Dec 28 exits Dec 31.
    dates=[(daily.index[i],side) for i,side in signals(np.r_[daily,daily.iloc[-1]],31,len(daily)-4)]
    op={'BTC':btc.loc[YEAR]}
    mark={}
    fund={}
    for s in COINS[1:]:
        op[s]=load(s,'klines').open
        mark[s]=load(s,'markPriceKlines')
        fund[s]=load(s,'fundingRate')
    return dates,pd.DataFrame(op),mark,pd.DataFrame(fund)


def leg(side,lev,fee,entry,exit,adverse,carry):
    # Mark extremes up to but excluding exit bar. Include exit open separately.
    r=adverse/entry
    equity=1+lev*(side*(r-1)-fee*(1+r)-side*carry/entry)
    if np.any(equity<=.005*lev*r):
        return -1.,1
    x=exit/entry
    ret=lev*(side*(x-1)-fee*(1+x)-side*carry[-1]/entry)
    return (-1.,1) if 1+ret<=.005*lev*x else (ret,0)


def study(dates,op,mark,fund):
    records=[]
    detail=[]
    for date,side in dates:
        i=op.index.get_loc(date)
        for minutes in (5,15,60):
            j=i+minutes//5
            a=j+1
            b=a+HOLD
            r=side*(op.iloc[j]/op.iloc[i]-1)
            rank=(r.drop('BTC')-r.BTC).sort_values(kind='stable')
            for n,(s,gap) in enumerate(rank.items()):
                m=mark[s].iloc[a:b+1]
                worst=m.low if side==1 else m.high
                adverse=np.r_[worst.iloc[:-1],m.open.iloc[-1]]
                rates=fund[s].iloc[a:b+1].to_numpy(copy=True)
                rates[0]=0
                carry=np.cumsum(rates*m.open.to_numpy())
                start,end=op[s].iloc[[a,b]].values
                key=dict(date=date.date(),side=side,minutes=minutes,symbol=s,
                         group='lag' if n<3 else 'strong')
                detail.append(dict(**key,gap=gap,entry=start,exit=end,
                                   follow=side*(end/start-1),funding=side*carry[-1]/start))
                for lev in (3,5,10):
                    for bp in (11,22):
                        pnl,hit=leg(side,lev,bp/10000,start,end,adverse,carry)
                        records.append(dict(**key,lev=lev,bp=bp,pnl=pnl,hit=hit))
    return pd.DataFrame(records),pd.DataFrame(detail)


def report(t):
    out=[]
    for basket,sub in [('all',t),*t.groupby('group')]:
        for (minutes,lev,bp),z in sub.groupby(['minutes','lev','bp']):
            g=z.groupby(['date','side']).agg(pnl=('pnl','mean'),hits=('hit','sum')).reset_index()
            x=g.pnl.to_numpy()
            w=np.array([min(.01,quarter(x[:i])) for i in range(30,len(x))])
            for label,u in [('both',g),*g.groupby('side')]:
                path=np.r_[1.,(1+.01*u.pnl.to_numpy()).cumprod()]
                out.append(dict(basket=basket,minutes=minutes,lev=lev,bp=bp,side=label,
                    trades=len(u),hits=u.hits.sum(),wins=(u.pnl>0).sum(),pct=100*(path[-1]-1),
                    dd=100*max(1-path/np.maximum.accumulate(path)),
                    kelly_n=len(w) if label=='both' else None,
                    kelly_pct=100*((1+w*x[30:]).prod()-1) if label=='both' and len(w) else None,
                    fixed_tail_pct=100*((1+.01*x[30:]).prod()-1) if label=='both' and len(w) else None))
    return pd.DataFrame(out)


def dependence(op):
    # Descriptive, all non-overlapping UTC intervals, outside the signal rule.
    out=[]
    for minutes in (5,15,60):
        r=op.iloc[::minutes//5].pct_change(fill_method=None).iloc[1:]
        for s in COINS[1:]:
            out.append(dict(minutes=minutes,symbol=s,n=len(r),corr=r.BTC.corr(r[s]),
                beta=r.BTC.cov(r[s])/r.BTC.var(),next_corr=r.BTC.corr(r[s].shift(-1)),
                reverse_corr=r[s].corr(r.BTC.shift(-1))))
    return pd.DataFrame(out)


if __name__=='__main__':
    data=panel()
    t,d=study(*data)
    dependence(data[1]).to_csv('correlations.csv',index=False,float_format='%.8g')
    report(t).to_csv('results.csv',index=False,float_format='%.8g')
    for m,g in d.groupby('minutes'):
        g.to_csv('legs%d.csv'%m,index=False,float_format='%.9g')
