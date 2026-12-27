"""RE91–100. Offline once inputs have been prepared."""
import sys
import hashlib
from pathlib import Path
import numpy as np
import pandas as pd

sys.path.insert(0,'../re8190')
import portfolio as p
from indices import ERAS, FEES

THIRD = np.array([1.,1.,1.,0.])/3
MAIN = ['RE81','RE85','RE91','RE92','RE93','RE94','RE96']


def combine(a,b):
    if not a.index.equals(b.index):
        raise ValueError('calendar')
    return a+b


def gold(q):
    return np.array([q/3,q/3,1/3,0.])


def paths(x,months,breadth):
    rules = [x.rolling(k).mean() for k in (50,100,200)]
    if min(months)<199 or len(months)!=len(breadth):
        raise ValueError('warm up')
    raw = 1-.25*sum((x<s).astype(int) for s in rules).iloc[months].to_numpy()
    reduced = np.maximum(.25,raw-.25*(np.asarray(breadth,dtype=float)<.5))
    prev = 1.
    result = []
    for value in reduced:
        prev = min(prev+.25,value)
        result.append(prev)
    return raw,result


def schedules(x,dates,breadth=None):
    out = {k:{} for k in MAIN}
    for weekly in (False,True):
        offsets = np.flatnonzero(~dates.to_period('W-FRI' if weekly else 'M').duplicated())
        idx = x.index.get_indexer(dates[offsets])-1
        b = [None]*len(idx) if breadth is None else breadth.reindex(x.index[idx]).to_list()
        if breadth is not None and pd.isna(b[1:]).any():
            raise ValueError('missing breadth')
        direct,narrow = paths(x,idx,b)
        stepped = p.levels(x.to_numpy(),idx,True)
        if not weekly:
            levels = dict(zip(offsets,stepped))
        last = {}
        for j,t in enumerate(offsets):
            targets = {'RE96':THIRD*stepped[j]} if weekly else {
                'RE81':THIRD,'RE85':THIRD*stepped[j],'RE92':gold(stepped[j]),
                'RE93':THIRD*direct[j],'RE94':THIRD*narrow[j]}
            for key,w in targets.items():
                if j==0 or dates[t].year!=dates[offsets[j-1]].year or not np.array_equal(last[key],w):
                    out[key][t] = w.copy()
                last[key] = w
    return out,levels


def replay(d,orders,name,cost,lag,initial=1000.):
    if name!='RE91':
        return p.simulate(d,orders[name],cost,lag,initial)
    a,b = [p.simulate(d,orders[k],cost,lag,initial/2) for k in ('RE81','RE85')]
    return combine(a[0],b[0]),a[1]+b[1],a[2]+b[2]


def trade(value,cash,target,fee):
    delta = min(target-value,cash/(1+fee))
    cost = abs(delta)*fee
    return value+delta,max(0.,cash-delta-cost),cost


def satellite(prices,rates,etf,targets,fee):
    cash,value,fees,peak = 50.,0.,0.,0.
    eq = []
    for i,(day,price) in enumerate(prices.items()):
        if i:
            value *= price/prices.iloc[i-1]
            cash += p.old.interest(cash,rates[i],1)
        if day in targets:
            value,cash,f = trade(value,cash,50*targets[day],fee)
            fees += f
        # Always constrain both the absolute sleeve and its closing account share.
        excess = (value-.05*(etf[i]+cash+value))/(1-.05*fee)
        cap = min(50.,value-max(0.,excess))
        value,cash,f = trade(value,cash,0. if i==len(prices)-1 else cap,fee)
        fees += f
        peak = max(peak,value/(etf[i]+cash+value))
        eq.append(value+cash)
    if peak>.050000001:
        raise ValueError('BTC cap')
    return pd.Series(eq,index=prices.index),fees,100*peak


def arrays(c,o,r,dates):
    return dates,o.loc[dates].values,c.loc[dates].values,r.loc[dates].values


def btc_cases(c,o,r,btc,dates,orders,levels,cost,lag):
    short = dates[dates<=btc.index[-1]]
    px = btc.loc[short[0]:short[-1]]
    rates = r.reindex(px.index,method='ffill').values
    etf,fees,_ = replay(arrays(c,o,r,short),orders,'RE85',cost,lag,950.)
    daily = etf.reindex(px.index,method='ffill').values
    for model in ('cash','static','RE95'):
        targets = {short[i+lag-1]:q if model=='RE95' else 1. for i,q in levels.items()
                   if i+lag<=len(short) and model!='cash'}
        sleeve,f,peak = satellite(px,rates,daily,targets,.001 if cost=='base' else .002)
        yield (model,short[-1].date(),*p.metric(etf+sleeve.loc[short]),fees+f,peak)


def crises():
    raw = pd.read_parquet('prices.parquet',columns=['date','ticker','adj_close','open','close'],
        filters=[('date','>=',pd.Timestamp('1999-01-01')),('date','<=',pd.Timestamp('2009-12-31')),
                 ('ticker','in',p.NAMES[:3])])
    raw['ao'] = raw.adj_close*(raw.open/raw.close)
    c,o = [raw.pivot(index='date',columns='ticker',values=k).sort_index() for k in ['adj_close','ao']]
    c,o = [x.reindex(columns=p.NAMES,fill_value=1.) for x in (c,o)]
    if hashlib.sha256(Path('history_rates.csv').read_bytes()).hexdigest()!='3f51eabdb74799391f2046b7cbec72ffd3ad49e66d22bda5f921a175fc6eb026':
        raise ValueError('rates')
    rate = pd.read_csv('history_rates.csv',index_col=0,parse_dates=True).DGS3MO.dropna()
    r = rate.reindex(c.index,method='ffill',tolerance=pd.Timedelta(days=7)).shift(2)
    for start,end in [('2000','2002'),('2008','2009')]:
        dates = c.loc[start:end].index
        orders,_ = schedules(c.SPY,dates)
        if start=='2000':
            for plan in orders.values():
                for w in plan.values():
                    w[2] = 0.
            for x in (c,o):
                x.loc[dates,'GLD'] = 1.
        d = arrays(c,o,r,dates)
        if any(not np.isfinite(a).all() for a in d[1:]):
            raise ValueError('crisis data')
        for cost in ('base','stress'):
            for lag in (1,2):
                for name in MAIN:
                    if name in ('RE94','RE96') or (start=='2000' and name=='RE92'):
                        continue
                    eq,f,n = replay(d,orders,name,cost,lag)
                    yield (start,cost,lag,name,*p.metric(eq),f,n)


def run():
    c,o,r,btc = p.load()
    b = pd.read_csv('../re5665/breadth.csv',index_col=0,parse_dates=True).breadth
    prior = pd.read_csv('../re8190/results.csv').query("mode=='raw'").set_index(['era','cost','lag','model'])
    rows,extra,ledger = [],[],[]
    for era,(start,end) in ERAS.items():
        dates = c.loc[start:end].index
        d = arrays(c,o,r,dates)
        orders,levels = schedules(c.SPY,dates,b)
        for k,plan in orders.items():
            for i,w in plan.items():
                ledger.append((era,k,dates[i].date(),*w[:3],1-w.sum()))
        for cost in ('base','stress'):
            for lag in (1,2):
                for name in MAIN:
                    key = era,cost,lag,name
                    eq,f,n = replay(d,orders,name,cost,lag)
                    summary = p.metric(eq)
                    if name in ('RE81','RE85'):
                        np.testing.assert_allclose(summary,prior.loc[key].iloc[1:7].astype(float).values,atol=1e-6,rtol=0)
                    rows.append((*key,*summary,f,n))
                extra.extend((era,cost,lag,*x) for x in btc_cases(c,o,r,btc,dates,orders,levels,cost,lag))
    fields = 'net cagr dd calmar vol no5 fees '
    key = 'era cost lag model '
    df = pd.DataFrame(rows,columns=(key+fields+'orders').split())
    df['passes'] = (df.cagr>=12)&(df.dd<15)&(df.no5>0)
    rank = df.groupby('model').agg(min_calmar=('calmar','min'),min_cagr=('cagr','min'),
        max_dd=('dd','max'),min_no5=('no5','min'),passes=('passes','sum'),cases=('net','size'))
    rank = rank.sort_values(['min_calmar','min_cagr'],ascending=False).reset_index()
    for name,tab,n in [('results',df,56),('ranking',rank,7),
            ('crises',pd.DataFrame(crises(),columns=(key+fields+'orders').split()),36),
            ('btc',pd.DataFrame(extra,columns=(key+'end '+fields+'peak_pct').split()),24),
            ('signals',pd.DataFrame(ledger,columns='era model first_open SPY QQQ GLD cash'.split()),len(ledger))]:
        if tab.isna().any().any() or len(tab)!=n:
            raise ValueError(name)
        tab.to_csv(name+'_91.csv',index=False,float_format='%.8f')


if __name__=='__main__':
    run()
