"""Offline attribution #2429. Only observed conflict-free entries.

Amounts in USDT. Signal returns at fixed 1,000 vs booked return at actual
historical simulated notional. Full coverage subsets are arithmetic only:
omitted assets do not free up capacity. The 2022 median cutoffs are applied
to subsequent years, including for observations after the basket changed.
"""
import csv
from collections import defaultdict
from datetime import datetime, timezone
from math import fsum, isfinite
from pathlib import Path
from statistics import median
import sys

# Full 59-month coverage per M14.39 missing.csv and coverage.csv.
FULL={'old':set('ALGO ETC DOGE LINK ADA AVAX'.split()),
      'new':set('BNB BCH DOT ATOM UNI'.split())}
ERAS={'2022-24':('2022','2023','2024'),'2025-Nov26':('2025','2026')}


def read(path):
    out=[]
    seen=set()
    with Path(path).open() as f:
        for x in csv.DictReader(f):
            t=int(x['t'])
            if not 1640995200<=t<1796083200 or t%900:
                raise ValueError('scope')
            dt=datetime.fromtimestamp(t,timezone.utc)
            key=x['basket'],x['coin'],t
            if (key in seen or x['basket'] not in FULL or x['month']!=dt.strftime('%Y-%m')
                    or x['week']!=dt.strftime('%G-%V')):
                raise ValueError('ledger')
            seen.add(key)
            x['year']=x['month'][:4]
            for k in ('turnover','amihud','gross','fees','funding','net','amount'):
                v=float(x[k])
                if not isfinite(v):
                    raise ValueError(k)
                x[k]=v
            if (x['conflict'] not in ('0','1') or x['filled'] not in ('0','1')
                    or not 0<=x['amount']<=1000 or (x['filled']=='1')!=(x['amount']>0)
                    or (x['conflict']=='1' and x['filled']=='1')
                    or min(x['fees'],x['turnover'],x['amihud'])<0
                    or abs(x['net']-(x['gross']-x['fees']-x['funding']))>0.0001):
                raise ValueError('accounting')
            if x['conflict']=='0':
                out.append(x)
    return out


def describe(rows,booked):
    trades=[(x,x['amount']/1000 if booked else 1.) for x in rows if not booked or x['amount']>0]
    totals={k:fsum(w*x[k] for x,w in trades) for k in ('gross','fees','funding','net')}
    values=[w*x['net'] for x,w in trades]
    winners=sorted((v for v in values if v>0),reverse=True)
    by_week=defaultdict(float)
    for x,w in trades:
        by_week[x['week']]+=w*x['net']
    top=fsum(winners[:5])
    n=len(values)
    d=dict(n=n,**totals,wins=len(winners),mean=totals['net']/n if n else None,
           mean_win=fsum(winners)/len(winners) if winners else None,
           losses=sum(v<0 for v in values),loss_sum=fsum(v for v in values if v<0),
           loss30=sum(v<=-30 for v in values),positive_sum=fsum(winners),
           top5_win_pct=100*top/fsum(winners) if winners else None,
           ex5_wins=totals['net']-top if len(winners)>=5 else None,
           ex5_weeks=totals['net']-fsum(sorted(by_week.values(),reverse=True)[:5]) if len(by_week)>5 else None)
    return {k:round(v,4) if isinstance(v,float) else v for k,v in d.items()}


def profiles(rows):
    for basket in FULL:
        group=[x for x in rows if x['basket']==basket]
        for period,years in {**ERAS,**{str(y):(str(y),) for y in range(2022,2027)}}.items():
            subset=[x for x in group if x['year'] in years]
            for universe in ('all','complete'):
                cut=[x for x in subset if universe=='all' or x['coin'] in FULL[basket]]
                for method in ('signal','booked'):
                    yield dict(basket=basket,period=period,universe=universe,method=method,
                               **describe(cut,method=='booked'))


def liquidity(rows):
    for basket in FULL:
        group=[x for x in rows if x['basket']==basket]
        if not group:
            continue
        for metric in ('amihud','turnover'):
            threshold=median(x[metric] for x in group if x['year']=='2022')
            for period,years in {'2023-24':('2023','2024'),'2025-Nov26':('2025','2026'),
                                 'all_after_2022':('2023','2024','2025','2026')}.items():
                for above in (False,True):
                    subset=[x for x in group if x['year'] in years and (x[metric]>threshold)==above]
                    for method in ('signal','booked'):
                        stats=describe(subset,method=='booked')
                        yield dict(basket=basket,period=period,metric=metric,median_2022=threshold,
                                   bucket='above' if above else 'at_or_below',method=method,
                                   **{k:stats[k] for k in ('n','net','mean','wins','loss30','ex5_weeks')})


def export(path,data):
    data=list(data)
    with open(path,'w',newline='') as f:
        out=csv.DictWriter(f,fieldnames=data[0],lineterminator='\n')
        out.writeheader()
        out.writerows(data)


if __name__=='__main__':
    data=read(sys.argv[1])
    export('diagnostics.csv',profiles(data))
    export('liquidity.csv',liquidity(data))
