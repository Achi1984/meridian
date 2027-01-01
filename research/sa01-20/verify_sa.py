"""SA11–18 independent check using units and a cash ledger. Python >=3.10."""
import csv
import gzip
from collections import defaultdict
from datetime import date
from math import sqrt
from statistics import stdev, correlation


def changes(nav):
    return [b / a - 1 for a,b in zip(nav,nav[1:])]


def path(rows, asset, fee):
    cash, units, costs = 1000., 0., 0.
    prices = [float(r[asset]) for r in rows]
    returns = changes(prices)
    values = {}
    for i in range(64,len(rows)):
        day, p = rows[i]['date'], prices[i]
        last = i == len(rows)-1
        if last or day[:7] != rows[i-1]['date'][:7]:
            sigma = stdev(returns[i-64:i-1]) * sqrt(252)
            weight = 0 if last else (min(1,.05/sigma) if sigma else 1.)
            gross = cash + units*p
            # Find post-cost NAV by contraction, independent of buy/sell formula.
            nav = gross
            for _ in range(10):
                delta = nav*weight - units*p
                nav = gross - abs(delta)*fee
            costs += abs(delta)*fee
            cash -= delta + abs(delta)*fee
            units += delta/p
        if units or values:
            values[day] = units*p + cash
    return values, costs


def verify():
    data = defaultdict(list)
    key = lambda r: (r['era'],r['cost'],r['lag'])
    with gzip.open('daily.csv.gz','rt') as f:
        for r in csv.DictReader(f):
            data[key(r)].append(r)
    with open('re_result.csv') as f:
        records = list(csv.DictReader(f))
    results = {(key(r),r['model']):r for r in records}
    if len(records)!=24 or len(results)!=24 or len(data)!=8:
        raise ValueError('incomplete or duplicate output')
    errors = []
    for case,rows in data.items():
        fee = {'base':.001,'stress':.0025}[case[1]]
        a,fa = path(rows,'RE81',fee)
        b,fb = path(rows,'RE134',fee)
        dates = list(a)
        mix = {d:(a[d]+b[d])/2 for d in dates}
        ar,br = changes(list(a.values())),changes(list(b.values()))
        days = (date.fromisoformat(dates[-1])-date.fromisoformat(dates[0])).days
        for model,curve,cost in [('RE81',a,fa),('RE134',b,fb),('mix',mix,(fa+fb)/2)]:
            actual = results[case,model]
            nav = list(curve.values())
            returns = changes(nav)
            peak,dd = 1000.,0.
            for x in nav:
                peak = max(peak,x)
                dd = max(dd,1-x/peak)
            checks = dict(start=dates[0],end=dates[-1],intervals=len(returns),
                end_usd=nav[-1],overlay_cost_usd=cost,
                cagr_pct=100*((nav[-1]/1000)**(365.2425/days)-1),dd_pct=100*dd,
                vol_pct=100*sqrt(252)*stdev(returns),loss_days=sum(x<0 for x in returns),
                common_loss_days=sum(x<0 and y<0 for x,y in zip(ar,br)),
                worst_day_pct=min(returns)*100,daily_corr=correlation(ar,br))
            for field,value in checks.items():
                ref = actual[field]
                if (ref!=value if isinstance(value,str) else abs(float(ref)-value)>5.1e-9):
                    errors.append((case,model,field,ref,value))
    if errors:
        raise ValueError(len(errors),errors[:12])
    print("All 24 rows verified")


if __name__ == '__main__':
    verify()
