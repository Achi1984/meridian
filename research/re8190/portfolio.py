"""RE81–90. Run from research/re8190. Research only."""
from pathlib import Path
import hashlib
import sys
import numpy as np
import pandas as pd

sys.path[:0] = ['../re7680','../re6670','../re5665']
import experiment as old
from study import drawdown
from indices import signals, ERAS, FEES

NAMES = ['SPY','QQQ','GLD','TLT']
MODELS = ['hold']+['RE'+str(i) for i in range(81,88)]
BTC_HASH = '06495ff8e643432e6948b7b4686ce44fc106217287dabdc1b38351d9ddec46c3'
CRISES = [('2018-10','2018-12'),('2020-01','2020-03'),('2022-01','2022-12')]


def load():
    with open('btc.csv','rb') as f:
        if hashlib.file_digest(f,'sha256').hexdigest()!=BTC_HASH:
            raise ValueError('BTC digest')
    btc = pd.read_csv('btc.csv',index_col='time',parse_dates=True).PriceUSD.loc['2015':'2026-05-22']
    if not btc.index.equals(pd.date_range('2015-01-01','2026-05-22')) or not btc.gt(0).all():
        raise ValueError('BTC coverage')
    previous = old.ASSETS
    try:
        old.ASSETS = NAMES
        c,o,r = old.load()
    finally:
        old.ASSETS = previous
    return c[NAMES],o[NAMES],r,btc


def solve(values,cash,w,fee,fixed):
    total = sum(values)+cash
    n = np.count_nonzero(abs(total*w-values)>1e-8)
    after = total
    for _ in range(12):
        updated = total-fixed*n-fee*np.abs(w*after-values).sum()
        if abs(updated-after)<1e-10:
            break
        after = updated
    if not (0<updated<=total+1e-9 and 0<=w.sum()<=1+1e-10 and min(w)>=0):
        raise ValueError('invalid allocation')
    return updated


def inverse(x):
    v = 1/x.std(axis=0,ddof=1)
    return v/v.sum()


def core(active):
    return (.6+.4*np.array(active))/3


def levels(x,months,gradual):
    current = 1.
    history = []
    for j,i in enumerate(months):
        target = 1-.25*sum(x[i]<np.mean(x[i+1-n:i+1]) for n in (50,100,200))
        limit = current+.25 if gradual else (1. if j%12==0 else current)
        current = min(target,limit)
        history.append(current)
    return history


def plans(c,dates):
    # First session of each month; observations end on the preceding session.
    starts = np.flatnonzero(~dates.to_period('M').duplicated())
    months = c.index.get_indexer(dates[starts])-1
    assert min(months)>=252 and len(months)==len(starts)
    ret = c.pct_change(fill_method=None).values
    flags = []
    for s in NAMES[:3]:
        a = signals(c[s],pd.Series(1.,index=c.index))
        flags.append((a.breakout & a.trend).values)
    a,b = [levels(c.SPY.values,months,v) for v in (False,True)]
    plans = {(m,r):{} for m in MODELS for r in ('raw','cap10')}
    last = {}
    for j,(i,t) in enumerate(zip(months,starts)):
        sample = ret[i-251:i+1]
        if j%12==0:
            inv = inverse(sample[:,:3])
        third = np.array([1/3,1/3,1/3,0])
        targets = dict(hold=third,RE81=third,RE82=np.r_[inv,0],
                       RE83=np.r_[core([f[i] for f in flags]),0],
                       RE84=third*a[j],RE85=third*b[j],
                       RE86=third*b[j]+np.array([0,0,1-b[j],0]),
                       RE87=np.full(4,.25))
        for m,w in targets.items():
            if j and (m=='hold' or (j%12 and np.array_equal(last[m],w))):
                continue
            vol = (sample@w).std(ddof=1)*np.sqrt(252)
            plans[m,'raw'][t] = w
            plans[m,'cap10'][t] = w*min(1.,.10/vol)
            last[m] = w
    return plans


def simulate(d,orders,cost,lag,initial=1000.):
    dates,opening,close,rf = d
    fee,fixed = FEES[cost]
    shares = np.zeros(4)
    cash = initial
    fees = 0.
    eq = []
    count = 0
    for i,day in enumerate(dates):
        if i:
            cash += old.interest(cash,rf[i],(day-dates[i-1]).days)
        key = i-lag+1
        if key in orders:
            w = orders[key]
            values = shares*opening[i]
            wealth = cash+sum(values)
            after = solve(values,cash,w,fee,fixed)
            count += np.count_nonzero(abs(wealth*w-values)>1e-8)
            fees += wealth-after
            shares = after*w/opening[i]
            cash = after*max(0.,1-w.sum())
        value = shares*close[i]
        total = cash+value.sum()
        if i==len(dates)-1:
            n = np.count_nonzero(value)
            exit_fee = fee*value.sum()+fixed*n
            fees += exit_fee
            count += n
            total -= exit_fee
        eq.append(total)
    return pd.Series(eq,index=dates),fees,count


def metric(eq):
    v = np.r_[1000.,eq.values]
    net = v[-1]-1000
    cagr = 100*((v[-1]/1000)**(365.25/((eq.index[-1]-eq.index[0]).days+1))-1)
    dd = drawdown(v)
    week = pd.Series(np.diff(v),index=eq.index).groupby(eq.index.to_period('W')).sum()
    return net,cagr,dd,cagr/dd,100*np.std(np.diff(v)/v[:-1],ddof=1)*np.sqrt(252),net-week.clip(lower=0).nlargest(5).sum()


def bitcoin(px,r,fee,etf,strict=False):
    # A separate 50 USD sleeve. No purchases after the first observation.
    units = 50/(px.iloc[0]*(1+fee))
    fees = 50-units*px.iloc[0]
    cash = 0.
    max_weight = 0.
    control = 50.
    marks = []
    for i,(day,p) in enumerate(px.items()):
        if i:
            cash += old.interest(cash,r[i],1)
            control += old.interest(control,r[i],1)
        sale = max(0.,units*p-50.)
        if strict:
            # After the sale the account loses the proportional execution fee.
            excess = units*p-.05*(etf[i]+cash+units*p)
            sale = max(sale,excess/(1-.05*fee))
        if i==len(px)-1:
            sale = units*p
        cash += sale*(1-fee)
        fees += sale*fee
        units -= sale/p
        max_weight = max(max_weight,units*p/(etf[i]+cash+units*p))
        marks.append((cash+units*p,control))
    return pd.DataFrame(marks,index=px.index,columns=['btc','cash']),fees,100*max_weight


def run():
    c,o,r,btc = load()
    rows,events,extra,ledger = [],[],[],[]
    for era,(start,end) in ERAS.items():
        dates = c.loc[start:end].index
        schedules = plans(c,dates)
        for (m,mode),orders in schedules.items():
            for i,w in orders.items():
                ledger.append((era,m,mode,dates[i].date(),*w,1-w.sum()))
        def arrays(ix):
            return ix,o.loc[ix].values,c.loc[ix].values,r.loc[ix].values
        d = arrays(dates)
        short = dates[dates<=btc.index[-1]]
        px = btc.loc[short[0]:short[-1]]
        rates = r.reindex(px.index,method='ffill').values
        for cost in ('base','stress'):
            for lag in (1,2):
                for (m,mode),orders in schedules.items():
                    eq,fees,n = simulate(d,orders,cost,lag)
                    key = (era,cost,lag,m,mode)
                    rows.append((*key,*metric(eq),fees,n))
                    for left,right in CRISES:
                        x = eq.loc[left:right]
                        if len(x):
                            prev = 1000. if x.index[0]==eq.index[0] else eq.loc[eq.index<x.index[0]].iloc[-1]
                            events.append((*key,left,100*(x.iloc[-1]/prev-1),
                                           drawdown(np.r_[prev,x.values])))
                etf,fees,_ = simulate(arrays(short),schedules['RE81','raw'],cost,lag,950.)
                daily = etf.reindex(px.index,method='ffill').values
                charge = .001 if cost=='base' else .002
                pair,btcfee,peak = bitcoin(px,rates,charge,daily)
                capped,capfee,cap_peak = bitcoin(px,rates,charge,daily,True)
                pair['capped'] = capped.btc
                if cap_peak>5.0000001:
                    raise ValueError('BTC weight')
                for k,charge,maximum in [('btc',btcfee,peak),('cash',0.,0.),('capped',capfee,cap_peak)]:
                    eq = etf+pair[k].loc[short]
                    extra.append((era,cost,lag,k,short[-1].date(),*metric(eq),fees+charge,maximum))
    keys = 'era cost lag model mode '
    fields = 'net cagr dd calmar vol no5 '
    df = pd.DataFrame(rows,columns=(keys+fields+'fees orders').split())
    rank = df.groupby(['mode','model']).agg(min_calmar=('calmar','min'),min_cagr=('cagr','min'),
        max_dd=('dd','max'),min_no5=('no5','min'),cases=('net','size')).reset_index()
    rank = rank.sort_values(['mode','min_calmar','min_cagr'],ascending=[True,False,False])
    rank['rank'] = rank.groupby('mode').cumcount()+1
    assert rank.cases.eq(8).all() and len(df)==128 and len(events)==192 and len(extra)==24
    for name,tab in [('results',df),('ranking',rank),
            ('events',pd.DataFrame(events,columns=(keys+'start return_pct dd').split())),
            ('btc_results',pd.DataFrame(extra,columns=('era cost lag sleeve end '+fields+'fees peak_btc_pct').split())),
            ('targets',pd.DataFrame(ledger,columns='era model mode first_open SPY QQQ GLD TLT cash'.split()))]:
        if tab.isna().any().any():
            raise ValueError(name)
        tab.to_csv(name+'.csv',index=False,float_format='%.8f')


if __name__=='__main__':
    run()
