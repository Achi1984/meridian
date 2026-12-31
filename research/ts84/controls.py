"""TS84–86: fixed defensive comparisons under the unchanged TS71 overlay."""
import sys
from pathlib import Path
from itertools import product
import numpy as np
import pandas as pd

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/'ts71'))
from study import checked, risk

FEES={'base':(.0003,.35),'stress':(.0006,.70)}
ASSETS=['SPY','QQQ','GLD']
TARGETS={'RE81':(1/3,1/3,1/3),'HalfCash':(1/6,1/6,1/6),'SPY_GLD':(.5,0,.5)}

def rebalance(values,cash,w,cost):
    """Solve fees paid from the same account, requiring the actual ticket count."""
    rate,ticket=FEES[cost]
    total=cash+values.sum()
    for orders in range(4):
        post=total
        for _ in range(16):
            post=total-orders*ticket-rate*np.abs(w*post-values).sum()
        if post>0 and np.count_nonzero(np.abs(w*post-values)>1e-8)==orders:
            return post*w,post*(1-w.sum())
    raise ValueError('inconsistent costs')

def control(data,name,cost,lag):
    if lag not in (1,2):
        raise ValueError('lag')
    w=np.array(TARGETS[name])
    close=data[ASSETS].to_numpy()
    opening=data[[s+'_open' for s in ASSETS]].to_numpy()
    rates=data.rate.to_numpy()
    dates=data.index
    if not (np.isfinite(close).all() and (close>0).all() and np.isfinite(rates).all()
            and dates.is_unique and dates.is_monotonic_increasing):
        raise ValueError('bad series')
    trade=set(np.flatnonzero(np.r_[True,np.diff(dates.year)!=0])+lag-1)
    if max(trade)>=len(data):
        raise ValueError('incomplete year start')
    shares=np.zeros(3)
    cash=1000.
    nav=[]
    for i,day in enumerate(dates):
        if i:
            cash+=max(0.,cash)*max(0.,rates[i]-.5)*(day-dates[i-1]).days/36500
        if i in trade:
            if not (np.isfinite(opening[i]).all() and (opening[i]>0).all()):
                raise ValueError('missing opening')
            values,cash=rebalance(shares*opening[i],cash,w,cost)
            shares=values/opening[i]
        nav.append(cash+shares@close[i])
    rate,ticket=FEES[cost]
    nav[-1]-=rate*(shares@close[-1])+ticket*np.count_nonzero(shares>1e-10)
    return pd.Series(nav,index=dates)

def compare():
    prices=checked('../ts84/inputs.csv.gz','18e9b76975b1ffbdf1c752648a71304e731900efb6d028ee19939250b14b2364')
    prices.index=pd.to_datetime(prices.date)
    original=checked('../ts61/daily.csv.gz','3cc00f4d7f91889ce8a65261dc6027529b580a7f006ff8e629cb59de45efcfe5')
    original.index=pd.to_datetime(original.date)
    rows=[]
    for era,cost,lag in product(['early','late'],FEES,[1,2]):
        d=original[(original.era==era)&(original.cost==cost)&(original.lag==lag)]
        data=prices.loc[d.index]
        for name in ['RE134',*TARGETS]:
            path=d.RE134 if name=='RE134' else control(data,name,cost,lag)
            if name=='RE81':
                np.testing.assert_allclose(path,d.RE81,rtol=0,atol=1e-7)
            stats,_=risk(path,.001 if cost=='base' else .002)
            rows.append(dict(era=era,cost=cost,lag=lag,model=name,**stats))
    return pd.DataFrame(rows)

if __name__=='__main__':
    print(compare().to_csv(index=False,float_format='%.8f'),end='')
