"""Empirical grids inferred strictly before entry, not historical exchange filters."""
from concurrent.futures import ThreadPoolExecutor
from datetime import date,timedelta
from decimal import Decimal
from functools import reduce
from math import gcd
from pathlib import Path
import csv,sys
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/'seven'))
from collect2366 import fetch

def grid(xs):
    a=[Decimal(s) for s in xs if Decimal(s)>0]
    if len(set(a))<10: raise ValueError('sparse')
    p=max(0,-min(v.as_tuple().exponent for v in a))
    n=reduce(gcd,(int(v.scaleb(p)) for v in a))
    return format(Decimal(n).scaleb(-p).normalize(),'f')

def bounds(r):
    return grid(x for a in r for x in a[1:5]),grid(x for a in r for x in [a[5],a[9]])

def collect(job):
    c,d=job
    if not c.isalnum() or not c.endswith('USDT') or not '2021-12-01'<=d<='2026-11-25': raise ValueError('scope')
    prior=date.fromisoformat(d)-timedelta(days=1)
    t=(prior-date(1970,1,1)).days*86400000
    try:
        r=fetch(c,str(prior))
        if len(r)!=1440 or any(int(a[0])!=t+i*60000 for i,a in enumerate(r)):
            raise ValueError('incomplete')
        tick,step=bounds(r)
        last_tick,last_step=bounds(r[-60:])
        return [c,d,prior,tick,step,last_tick,last_step,'']
    except Exception as e:
        return [c,d,prior,'','','','',repr(e)[:100]]

if __name__=='__main__':
    i=int(sys.argv[1])
    if not 0<=i<4: raise ValueError('shard')
    jobs=set()
    for b in [10,20]:
        with (HERE.parent/f'ok70/Binance_both_{b}.csv').open() as f:
            jobs.update((a['coin'],a['day']) for a in csv.DictReader(f))
    with (HERE/f'grid{i}.csv').open('w') as f,ThreadPoolExecutor(4) as pool:
        w=csv.writer(f,lineterminator='\n')
        w.writerow(['coin','day','prior','tick','step','hour_tick','hour_step','error'])
        w.writerows(pool.map(collect,sorted(jobs)[i::4]))
