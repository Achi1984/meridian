"""Reconcile committed outputs without downloading source data."""
from pathlib import Path
import math,json,csv
from collections import Counter
from datetime import date,timedelta


def audit():
    report = json.loads(Path('results.json').read_text())
    with open('weekly.csv') as file:
        w = list(csv.DictReader(file))
    with open('daily.csv') as file:
        d = list(csv.DictReader(file))
    if len(w)!=261 or len(d)!=1826:
        raise ValueError('calendar')
    by_id = Counter()
    age = 0
    for j,r in enumerate(w):
        age = age+1 if r['phase']=='bull' else 0
        if r['day']!=str(date(2022,1,3)+timedelta(weeks=j)) or int(r['age'])!=age:
            raise ValueError('sequence')
        if r['top_reason']=='eligible':
            if abs(float(r['top_usdt'])/float(r['top_usd'])-1)>.1:
                raise ValueError('anchor')
            by_id[r['top_id']] += 1
    print('Eligible IDs',len(by_id),sum(by_id.values()))
    for mode,r in report['7bp_lag0'].items():
        factors = sorted([1+float(x[mode]) for x in w],reverse=True)
        if round(1000*math.prod(factors),2)!=r['end']:
            raise ValueError(mode)
        for n in (1,3,5):
            if round(1000*math.prod(factors[n:]),2)!=r['without_top'][str(n)]:
                raise ValueError(n)
        peak,dd = 1000.,0.
        for j,x in enumerate(d):
            if x['date']!=str(date(2022,1,1)+timedelta(days=j)):
                raise ValueError(j)
            v = float(x[mode])
            peak = max(peak,v)
            dd = min(dd,v/peak-1)
        if round(dd*100,3)!=r['dd'] or round(v,2)!=r['end']:
            raise ValueError('daily')
        if abs(1000+sum(r['gross'].values())-r['cost']-r['end'])>.03:
            raise ValueError('attribution')
    print('OK')


if __name__=='__main__':
    audit()
