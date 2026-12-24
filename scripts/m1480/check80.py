"""Reconcile published weekly figures, coin contributions and control rows."""
import csv
from math import fsum
from pathlib import Path


def rows(name):
    with Path(name+'.csv').open() as f:
        return list(csv.DictReader(f))


def verify(folder):
    results=rows(folder+'results')
    weekly=rows(folder+'weekly')
    for x in results:
        values=[float(w[x['rule']+x['bp']]) for w in weekly if w['basket']==x['basket']]
        if len(values)!=(206 if x['basket'] in ('old','new') else 101):
            raise ValueError('calendar')
        for k,v in [('net',values),('ex5',sorted(values)[:-5])]:
            if abs(fsum(v)-float(x[k]))>.0052:
                raise ValueError((folder,x,k))
    return results


if __name__=='__main__':
    prior=verify('../m1475/')
    current=verify('')
    coins=rows('age_coins')
    for x in current:
        if x['bp']=='7':
            value=fsum(float(c[x['rule']]) for c in coins if c['basket']==x['basket'])
            if abs(value-float(x['net']))>.08:
                raise ValueError('coin attribution')
        if x['rule'] in ('pause','oi'):
            ref=next(r for r in prior if all(r[k]==x[k] for k in ('basket','rule','bp')))
            if any(ref[k]!=x[k] for k in ('net','dd_pct','trades','ex5')):
                raise ValueError('reference drift')
    print('Verified',len(prior)+len(current),'account rows.')
