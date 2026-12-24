"""Exploratory paired four-week resampling, M14.35."""
from datetime import date,timedelta
from statistics import quantiles
import csv,random


def interval(xs):
    rng=random.Random(2433)
    draws=[]
    for _ in range(10000):
        sample=[]
        while len(sample)<len(xs):
            i=rng.randrange(len(xs))
            sample.extend(xs[(i+j)%len(xs)] for j in range(4))
        draws.append(sum(sample[:len(xs)]))
    q=quantiles(draws,n=40,method='inclusive')
    return round(q[0],2),round(q[-1],2)


if __name__=='__main__':
    with open('weeks.csv') as f:
        rows={r['week']:r for r in csv.DictReader(f)}
    weeks=[(date(2024,12,30)+timedelta(weeks=i)).strftime('%G-%V') for i in range(101)]
    if not set(rows)<=set(weeks):
        raise ValueError('scope')
    with open('robust.csv','w') as f:
        w=csv.writer(f)
        w.writerow(['measure','net','p025','p975'])
        for key in ('veto_7','veto_14','increment_7'):
            def value(r):
                return float(r['veto_7'])-float(r['base_7']) if key=='increment_7' else float(r[key])
            xs=[value(rows[t]) if t in rows else 0 for t in weeks]
            w.writerow([key,round(sum(xs),2),*interval(xs)])
