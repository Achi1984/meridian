"""RE98/99. Xetra EUR illustration, not a tax return."""
import hashlib
import json
from pathlib import Path
import subprocess
import numpy as np
import pandas as pd
import study91 as s

TICKERS = ('SXR8','SXRV','PPFB')
URL = 'https://query2.finance.yahoo.com/v8/finance/chart/{}.DE?period1=1356998400&period2=1796083200&interval=1d'


def data():
    quotes = []
    for name in TICKERS:
        file = Path(name+'.DE.json')
        if not file.exists():
            subprocess.run(['curl','-fsSL','-A','Mozilla/5.0',URL.format(name),'-o',str(file)],check=True)
        a = json.loads(file.read_text())['chart']['result'][0]
        if a['meta']['currency']!='EUR' or a['meta']['symbol']!=name+'.DE':
            raise ValueError(name)
        ix = pd.to_datetime(a['timestamp'],unit='s').normalize()
        x = pd.DataFrame(a['indicators']['quote'][0],index=ix)[['open','close']].loc[:'2026-11-30']
        quotes.append(x)
    table = pd.concat(quotes,axis=1,keys=TICKERS).dropna()
    if not table.index.is_unique or not (table>0).all().all():
        raise ValueError('bad prices')
    digest = hashlib.sha256(table.to_csv(float_format='%.6f').encode()).hexdigest()
    if digest!='cc33ad96de84beea0cb175951d8d7c60c3681dcc33646605152d183ca4410ea2':
        raise ValueError('Xetra series revised')
    dates = table.loc['2022':].index
    x = quotes[0].close.dropna()
    # Full SXR8 history, even before the gold listing. Enforce last signal dates.
    firsts = dates[~dates.to_period('M').duplicated()]
    if not np.array_equal(x.index[x.index.get_indexer(firsts)-1],table.index[table.index.get_indexer(firsts)-1]):
        raise ValueError('month-end mismatch')
    return table.loc[dates].xs('open',axis=1,level=1),table.loc[dates].xs('close',axis=1,level=1),s.schedules(x,dates)[0]


def account(o,c,plan,capital,fixed,whole):
    shares = np.zeros(3)
    basis = np.zeros(3)
    fees = 0.
    cash = capital
    gains = {}
    curve = []
    missing = n = 0
    for i,day in enumerate(c.index):
        for price,w in [(o.iloc[i].values,plan.get(i)),(c.iloc[i].values,np.zeros(4) if i==len(c)-1 else None)]:
            if w is None:
                continue
            v = shares*price
            if v.sum()+cash<=fixed*np.count_nonzero(abs((v.sum()+cash)*w[:3]-v)>1e-8):
                raise ArithmeticError(str(day.date()))
            after = s.p.solve(v,cash,w[:3],.0005,fixed)
            new = w[:3]*after/price
            if whole:
                new = np.floor(new)
            missing += int(np.any((w[:3]>0)&(new==0)))
            delta = new-shares
            cost = .0005*np.abs(delta*price).sum()+fixed*(np.abs(delta*price)>1e-8).sum()
            n += (np.abs(delta*price)>1e-8).sum()
            cash -= delta@price+cost
            if cash < -1e-6:
                raise ValueError('overdraw')
            fees += cost
            gains[day.year] = gains.get(day.year,0.)+np.maximum(-delta,0.)@(price-basis)
            basis = np.divide(shares*basis+np.maximum(delta,0.)*price,
                              shares+np.maximum(delta,0.),out=np.zeros(3),where=(shares+np.maximum(delta,0.))>0)
            shares = new
        curve.append(cash+shares@c.iloc[i].values)
    np.testing.assert_allclose(sum(gains.values())-fees,cash-capital,atol=1e-6)
    return np.array(curve),fees,n,missing,pd.Series(gains)


def run():
    o,c,plans = data()
    rows = []
    print(o.iloc[0],o.index[[0,-1]])
    for capital,whole in [(1000,False),(1000,True),(10000,True)]:
        for fixed in (1.,5.9):
            for name in s.MAIN[:5]:
                sleeves = ['RE81','RE85'] if name=='RE91' else [name]
                try:
                    parts = [account(o,c,plans[k],capital/len(sleeves),fixed,whole) for k in sleeves]
                except ArithmeticError as exc:
                    rows.append((name,capital,whole,fixed,*([None]*7),'fees_exhausted_'+str(exc)))
                    continue
                eq,fees,n,missing,gains = [sum(items) for items in zip(*parts)]
                tax = .275*gains.clip(lower=0.).sum()
                net = eq[-1]-capital
                rows.append((name,capital,whole,fixed,n,missing,fees,net,tax,net-tax,
                             s.p.drawdown(np.r_[capital,eq]),'incomplete' if missing else 'ok'))
    pd.DataFrame(rows,columns=('model eur whole fixed orders incomplete_targets fees profit '
                               'tax_proxy after_proxy dd_pre_tax status').split()).to_csv('euro.csv',index=False,float_format='%.6f')


if __name__=='__main__':
    run()
