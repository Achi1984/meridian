"""RE106–109. Whole units, modeled costs and a reporting-data sensitivity."""
import pandas as pd
import numpy as np
from run101 import obtain,s,p,END,Path,json,hashlib
ASSETS=['SPYL','XNAS','PPFB']


def market():
    tables = {}
    for symbol in ASSETS+['SXR8']:
        file = symbol+'.json'
        start = 1356998400 if symbol=='SXR8' else 1672531200
        obtain(file,f'https://query2.finance.yahoo.com/v8/finance/chart/{symbol}.DE?period1={start}&period2=1796083200&interval=1d')
        a = json.loads(Path(file).read_text())['chart']['result'][0]
        if a['meta']['symbol']!=symbol+'.DE' or a['meta']['currency']!='EUR':
            raise ValueError(symbol)
        t = pd.DataFrame(a['indicators']['quote'][0],index=pd.to_datetime(a['timestamp'],unit='s').normalize())
        tables[symbol] = t.loc[:END,['open','close']].dropna()
    x = tables.pop('SXR8').close.loc['2023':]
    m = pd.concat(tables,axis=1).dropna().loc['2024':]
    digest = hashlib.sha256((m.to_csv(float_format='%.6f')+x.to_csv(float_format='%.6f')).encode()).hexdigest()
    if digest!='2f76620a7ea7a9a7f1380354ec6dd8a375753c60025edd92ae72fad17fe8e5de':
        raise ValueError('EUR data revised')
    if not m.index.is_unique or not (m>0).all().all():
        raise ValueError('Xetra')
    return m.xs('open',axis=1,level=1),m.xs('close',axis=1,level=1),x


def minimum(fixed):
    return fixed/.005


def rebalance(q,cash,basis,prices,w,fixed,limit):
    capital = q@prices+cash
    target = np.floor(w*capital/prices).astype(int)
    fees = gain = 0.
    skipped = count = 0
    # Sell first. Then largest gross deficit first, no overdrafts.
    for j in np.argsort((target-q)*prices,kind='stable').tolist():
        delta = target[j]-q[j]
        if delta>=0:
            continue
        gross = -delta*prices[j]
        if gross<limit:
            skipped += 1
            continue
        cost = fixed+.0005*gross
        cash += gross-cost
        gain += -delta*(prices[j]-basis[j])
        q[j] = target[j]
        fees += cost
        count += 1
    for j in np.argsort((q-target)*prices,kind='stable'):
        if target[j]<=q[j]:
            continue
        buy = min(target[j]-q[j],max(0,int((cash-fixed)/(prices[j]*1.0005))))
        gross = buy*prices[j]
        if not buy or gross<limit:
            skipped += 1
            continue
        cost = fixed+.0005*gross
        cash -= gross+cost
        basis[j] = (q[j]*basis[j]+gross)/(q[j]+buy)
        q[j] += buy
        fees += cost
        count += 1
    assert cash>=-1e-7 and abs(q@prices+cash+fees-capital)<1e-6
    return cash,fees,gain,count,skipped


def run():
    o,c,x = market()
    reports = pd.read_csv('reports.csv',index_col=0,parse_dates=True)
    if not reports.index.isin(c.index).all():
        raise ValueError('missing reporting day')
    plans,monthly = s.schedules(x,c.index)
    cases = {'annual':plans['RE81'],'original':plans['RE85'],
             'quarter':{i:s.THIRD*v for i,v in list(monthly.items())[::3]}}
    cases['quarter_min'] = cases['quarter']
    out,log = [],[]
    for seed in (1000,10000):
        for fixed in (0.,.99,1.,5.9):
            for name,plan in cases.items():
                key = (seed,fixed,name)
                q,basis = np.zeros(3,dtype=int),np.zeros(3)
                cash = float(seed)
                fees = proxy = correction = 0.
                gains = {}
                orders = skipped = missing = 0
                curve = []
                for i,day in enumerate(c.index):
                    if i in plan:
                        limit = minimum(fixed) if name=='quarter_min' and i else 0.
                        cash,f,g,n,k = rebalance(q,cash,basis,o.iloc[i].values,plan[i][:3],fixed,limit)
                        fees += f
                        orders += n
                        skipped += k
                        gains[day.year] = gains.get(day.year,0.)+g
                        missing += int((q==0).any())
                    if day in reports.index:
                        a = reports.loc[day]
                        j = ASSETS.index(a.ticker)
                        tax = q[j]*max(0.,a.age_usd*.275-a.credit_usd)/a.usd_per_eur
                        adj = a.basis_usd/a.usd_per_eur
                        basis[j] += adj
                        proxy += tax
                        correction += q[j]*adj
                        log.append((*key,a.report_id,q[j],tax,q[j]*adj))
                    if i==len(c)-1:
                        cash,f,g,n,_ = rebalance(q,cash,basis,c.iloc[i].values,np.zeros(3),fixed,0.)
                        fees += f
                        orders += n
                        gains[day.year] = gains.get(day.year,0.)+g
                    curve.append(cash+q@c.iloc[i].values)
                assert abs(cash-seed-(sum(gains.values())+correction-fees))<1e-5
                tax = proxy+.275*sum(max(0.,v) for v in gains.values())
                out.append((*key,orders,skipped,missing,fees,cash-seed,p.drawdown(np.r_[seed,curve]),proxy,correction,tax,cash-seed-tax))
    cols = 'eur fixed rule '
    pd.DataFrame(out,columns=(cols+'orders skipped incomplete fees net dd fund_tax basis_adj total_tax after_proxy').split()).to_csv('euro.csv',index=False,float_format='%.6f')
    pd.DataFrame(log,columns=(cols+'report units estimated_tax basis_adj').split()).to_csv('events.csv',index=False,float_format='%.6f')


if __name__=='__main__':
    run()
