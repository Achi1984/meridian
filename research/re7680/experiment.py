"""RE76–80. Run in research/re7680. No broker or operational imports."""
import hashlib
from pathlib import Path
import sys
import numpy as np
import pandas as pd

sys.path[:0] = ['../re6670', '../re5665']
from study import trade, summary
from indices import signals, FEES, ERAS
from fetch import DIGEST

ASSETS = ['SPY', 'QQQ', 'GLD']
RATE_HASH = 'ad1fe01f82d2368dd57b164cf0f41d895aa1ae43a2dd789d53507cd5f7b92703'


def load():
    for path, digest in [('prices.parquet', DIGEST['prices']), ('rates.csv', RATE_HASH)]:
        with open(path, 'rb') as f:
            if hashlib.file_digest(f, 'sha256').hexdigest() != digest:
                raise ValueError(path)
    p = pd.read_parquet('prices.parquet', columns=['date','ticker','open','close','adj_close'],
        filters=[('ticker','in',ASSETS), ('date','>=',pd.Timestamp('2013-01-01')),
                 ('date','<=',pd.Timestamp('2026-11-30'))])
    p['opening'] = p.adj_close*(p.open/p.close)
    c, o = [p.pivot(index='date',columns='ticker',values=k).sort_index()
            for k in ('adj_close','opening')]
    rates = pd.read_csv('rates.csv',index_col=0,parse_dates=True).DGS3MO.dropna()
    r = rates.reindex(c.index,method='ffill',tolerance=pd.Timedelta(days=7)).shift(2)
    if not ((c>0).all().all() and (o>0).all().all() and r.loc['2014':].notna().all()
            and c.index[-1]==pd.Timestamp('2026-11-30')):
        raise ValueError('incomplete data')
    return c,o,r


def inputs(c,o,r,lag):
    s = signals(c,pd.Series(1.,index=c.index))
    return pd.DataFrame(dict(close=c,opening=o,rate=r,hold=1.,
        mix=s.breakout.astype(float).shift(lag),
        phase=(s.breakout & s.trend).astype(float).shift(lag)))


def interest(cash, rate, days):
    return max(0.,cash)*max(rate-.5,0.)*days/36500


def sleeve(d, model, capital, costs, paid):
    cash = capital
    qty = basis = fees = income = 0.
    prev = None
    curve, sales = [], []
    for row in d.itertuples():
        t = row.Index
        if prev is not None and paid:
            amount = interest(cash,row.rate,(t-prev).days)
            cash += amount
            income += amount
        if model!='matched' or prev is None or t.year!=prev.year:
            target = getattr(row, model)
            cash,qty,basis,fee,pnl = trade(cash,qty,basis,row.opening,target,*costs)
            fees += fee
            if pnl is not None:
                sales.append((t,pnl))
        if t==d.index[-1] and qty:
            cash,qty,basis,fee,pnl = trade(cash,qty,basis,row.close,0.,*costs)
            fees += fee
            sales.append((t,pnl))
        curve.append(cash+qty*row.close)
        prev = t
    np.testing.assert_allclose(sum(v for _,v in sales)+income, cash-capital,atol=1e-6)
    return pd.Series(curve,index=d.index),sales,fees,income


def combine(parts):
    eq,sales,fees,income = zip(*parts)
    return sum(eq),sum(sales,[]),sum(fees),sum(income)


def portfolio(d, model, capital, costs, paid):
    if model in ('hold','matched'):
        return sleeve(d,model,capital,costs,paid)
    return combine([sleeve(d,k,capital/2,costs,paid) for k in ('hold',model)])


def weight(a,b):
    if len(a)!=252 or len(b)!=252 or a.isna().any() or b.isna().any() or b.std()<=0:
        raise ValueError('risk history')
    return min(1.,a.std()/b.std())


def matched(d,start,end,model):
    # Rebuild at each boundary with no terminal sale costs in the gross shadow.
    period = d.loc[start:end].copy()
    history = []
    for year, block in period.groupby(period.index.year):
        first = block.index[0]
        anchor = '2014-01-01' if year==period.index[0].year else start
        prior = d.loc[anchor:first].iloc[:-1]
        a,b = [portfolio(prior,k,1000,(0.,0.),False)[0].pipe(lambda x:x/x.shift().fillna(1000)-1).iloc[-252:]
               for k in (model,'hold')]
        w = weight(a,b)
        period.loc[block.index,'matched'] = w
        history.append((year,w))
    return period,history


def windows(eq):
    m = eq.groupby(eq.index.to_period('M')).last()
    return (m/m.shift(12).fillna(1000)-1).iloc[11:]


def score(x,ref):
    eq,sales,fees,income = x
    n,net,dd,vol,ns,nm,_ = summary(eq,sales,fees)
    years = ((eq.index[-1]-eq.index[0]).days+1)/365.25
    cagr = 100*((eq.iloc[-1]/1000)**(1/years)-1)
    delta = windows(eq)-windows(ref[0])
    return (net,dd,vol,cagr,cagr/dd,income,fees,ns,nm,net+1000-ref[0].iloc[-1],
            int((delta>1e-10).sum()),len(delta))


def run():
    c,o,r = load()
    rows,weights = [],[]
    old = pd.read_csv('../re6670/scores.csv').set_index(['symbol','era','cost','model'])
    for era,(start,end) in ERAS.items():
        for lag in (1,2):
            data = {s:inputs(c[s],o[s],r,lag) for s in ASSETS}
            cache = {}
            for s in ASSETS[:2]:
                for k in ('mix','phase'):
                    cache[s,k],hist = matched(data[s],start,end,k)
                    weights.extend((era,lag,s,k,*pair) for pair in hist)
            for cost in ('base','stress'):
                fees = FEES[cost]
                def record(s,name,x,ref):
                    rows.append((era,lag,cost,s,name,*score(x,ref)))
                for s in ASSETS[:2]:
                    hold = portfolio(cache[s,'mix'],'hold',1000,fees,False)
                    record(s,'hold',hold,hold)
                    for k,paid,name in [('mix',False,'RE76'),('mix',True,'RE77'),('phase',True,'RE78')]:
                        d = cache[s,k]
                        ref = portfolio(d,'matched',1000,fees,paid)
                        x = portfolio(d,k,1000,fees,paid)
                        record(s,name,x,ref)
                        record(s,name+'_ref',ref,ref)
                        if not paid:
                            prior = old.loc[s,era,cost,'mix_normal' if lag==1 else 'mix_delay']
                            np.testing.assert_allclose(score(x,ref)[:3],
                                [prior.net,prior.dd_pct,prior.vol_pct],atol=1e-6,rtol=0)
                basket = [combine([portfolio(data[s].loc[start:end],k,1000/3,fees,True)
                                   for s in ASSETS]) for k in ('hold','phase')]
                record('TRIO','hold',basket[0],basket[0])
                record('TRIO','RE79',basket[1],basket[0])
    tab = pd.DataFrame(rows,columns=('era lag cost asset model net dd vol cagr calmar interest fees '
                                      'no5_sales no5_mtm excess wins windows').split())
    if len(tab)!=128 or tab.isna().any().any():
        raise ValueError('scenario coverage')
    tab['pass_case'] = ((tab.net>0)&(tab.excess>1e-8)&(tab.no5_sales>0)&
                        (tab.no5_mtm>0)&(2*tab.wins>tab.windows))
    for _,g in tab.groupby(['era','lag','cost','asset']):
        refs = g.set_index('model').dd
        for i,k in g.model.items():
            ref = k+'_ref' if k in ('RE76','RE77','RE78') else 'hold'
            tab.loc[i,'pass_case'] &= bool(tab.loc[i,'dd']<=refs[ref])
    rank = tab.groupby(['era','asset','model']).agg(worst_calmar=('calmar','min'),
        min_net=('net','min'),max_dd=('dd','max'),passes=('pass_case','sum'),
        cases=('net','size')).reset_index().sort_values(
        ['era','worst_calmar','min_net'],ascending=[True,False,False])
    rank['rank'] = rank.groupby('era').cumcount()+1
    assert rank.cases.eq(4).all()
    for name,frame in [('results',tab),('ranking',rank),
            ('weights',pd.DataFrame(weights,columns='era lag asset strategy year weight'.split()))]:
        frame.to_csv(name+'.csv',index=False,float_format='%.8f')


if __name__=='__main__':
    run()
