"""One shared account, minute open marks, no exchanges or orders."""
import numpy as np
import pandas as pd
from risk_data import START,COINS,verify,load
from follow import states
from speed import base, reprice
from lead import quarter


def slots(bars,hold):
    b=bars.shift()
    ok=((b.high>=1.02*bars.open.shift(4)) & (b.close<b.open)
        & (b.close<=.995*b.high) & (b.volume>=1.5*b.volume.shift().rolling(96).median()))
    chosen=[]
    n=hold//15
    for i in np.flatnonzero(ok):
        if bars.index[i]>=START and i+n+2<len(bars) and (not chosen or i>=chosen[-1]+n):
            chosen.append(i)
    at=bars.index[chosen]
    if (bars.volume.shift().rolling(97).min().loc[at]<=0).any():
        raise ValueError('inactive signal history')
    return at


def universe():
    files=verify()
    flags=states(load(files,'BTC','5m').open.iloc[::288])
    op={}
    carry={}
    schedules={}
    for c in COINS:
        bars=load(files,c,'5m').resample('15min').agg(dict(open='first',high='max',
                                                          low='min',close='last',volume='sum'))
        minute=load(files,c,'1m')
        prices=minute.open
        rates=load(files,c,'fundingRate')
        paid=(prices.loc[rates.index]*rates).reindex(prices.index,fill_value=0).cumsum()
        op[c]=prices.values
        carry[c]=paid.values
        for hold in (120,240):
            at=slots(bars,hold)
            status=flags.reindex(at-pd.Timedelta('1ns'),method='ffill')
            if c=='ALGO' and hold==120:
                original=base()
                np.testing.assert_array_equal(original.time.to_numpy(),at.to_numpy())
                np.testing.assert_array_equal(original.state.to_numpy(),status.to_numpy())
                reprice(original,prices,paid,0)
                reprice(original,prices,paid,30)
            a=at[status==1]+pd.Timedelta('1min')
            if any((minute.volume.loc[t]<=0).any() for t in (a,a+pd.Timedelta(minutes=hold))):
                raise ValueError('inactive trade bar')
            schedules[c,hold]=prices.index.get_indexer(a)
    return op,carry,schedules


def mark(prices,carry,i,h,bp):
    p=prices[i:i+h+1]
    # Per unit of entry notional, with accrued funding and actual model fees.
    path=(p-p[0]-(carry[i:i+h+1]-carry[i]))/p[0]-bp/10000
    path[-1]-=bp/10000*p[-1]/p[0]
    return path


def orders(op,carry,schedules,bp):
    result=[]
    for (c,h),at in schedules.items():
        returns=[]
        for i in at:
            n=(at+h).searchsorted(i,side='left')
            f=quarter(returns[:n])*n/(n+30) if n>=30 else 0.
            path=mark(op[c],carry[c],i,h,bp)
            result.append((i,c,h,n,f,path))
            returns.append(path[-1])
    return sorted(result,key=lambda r:r[:3])


def replay(events,guard):
    # Orders scheduled for minute i use marks through i-1 only. A scheduled
    # exit at i releases its reserved nominal before entering at the same open.
    end=max(i+h for i,_,h,*_ in events)
    change=np.zeros(end+1)
    active=[]
    log=[]
    peak=1000.
    start=1000.
    nav=1000.
    frozen=False
    paused=False
    cursor=0
    for i,c,h,n,f,path in events:
        if i<cursor:
            raise ValueError('out of order')
        while cursor<i:
            if cursor%1440==0:
                start=nav
                paused=False
            nav+=change[cursor]
            peak=max(peak,nav)
            paused=paused or nav<=.99*start
            frozen=frozen or nav<=.9*peak
            cursor+=1
        active=[lot for lot in active if lot[0]>i]
        reserved=sum(lot[2] for lot in active)
        ask=min(1000.,nav)*f
        amount=0.
        if n<30:
            reason='warmup'
        elif f==0:
            reason='zero'
        elif guard and frozen:
            reason='drawdown'
        elif guard and paused:
            reason='daily'
        elif guard and any(lot[1]==c for lot in active):
            reason='duplicate'
        else:
            amount=min(ask,max(0.,nav*(.25 if guard else 1.)-reserved))
            reason='full' if amount==ask else ('partial' if amount>0 else 'capacity')
        if amount:
            active.append((i+h,c,amount))
            change[i:i+h+1]+=amount*np.diff(path,prepend=0.)
        log.append(dict(at=i,coin=c,hold=h,n=n,f=f,reason=reason,usd=amount,
                        pnl=amount*path[-1],reserved=reserved+amount,nav=nav))
    log=pd.DataFrame(log)
    equity=np.r_[1000.,1000.+np.cumsum(change)]
    np.testing.assert_allclose(equity[-1],1000+log.pnl.sum(),rtol=0,atol=1e-8)
    return log,equity


def study():
    op,carry,schedules=universe()
    summary=[]
    sleeves=[]
    for bp in (7,14):
        events=orders(op,carry,schedules,bp)
        for guard in (False,True):
            log,equity=replay(events,guard)
            days=np.r_[equity[::1440],equity[-1]]
            daily=days[1:]/days[:-1]-1
            key=dict(bp=bp,guard=guard)
            summary.append(dict(**key,count=len(log),trades=(log.usd>0).sum(),end=equity[-1],
                dd_pct=100*max(1-equity/np.maximum.accumulate(equity)),
                worst_day_pct=100*daily.min(),max_reserved_pct=100*(log.reserved/log.nav).max(),
                **{reason:(log.reason==reason).sum() for reason in
                   ['warmup','zero','full','partial','capacity','duplicate','daily','drawdown']}))
            for (coin,hold),g in log.groupby(['coin','hold']):
                sleeves.append(dict(**key,coin=coin,hold=hold,signals=len(g),positive=(g.f>0).sum(),
                    trades=(g.usd>0).sum(),pnl=g.pnl.sum(),entry_usd=g.usd.sum()))
            if guard:
                detail=log[log.f>0].copy()
                detail['at']=START+pd.to_timedelta(detail['at'],unit='min')
                detail.to_csv(f'risk_log{bp}.csv',index=False,float_format='%.10g')
    pd.DataFrame(summary).to_csv('risk195.csv',index=False,float_format='%.10g')
    pd.DataFrame(sleeves).to_csv('risk_sleeves.csv',index=False,float_format='%.10g')


if __name__=='__main__':
    study()
