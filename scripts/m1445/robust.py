"""Exploratory paired resampling, no feedback to strategies."""
import csv
import random
from statistics import quantiles
from pathlib import Path


def rows(name):
    with Path(name+'.csv').open() as f:
        return list(csv.DictReader(f))


def run():
    weeks, months, results = map(rows, ('weekly','months','results'))
    report = []
    for basket in ('old','new'):
        w = [x for x in weeks if x['basket']==basket]
        n = len(w)
        for r in results:
            if r['basket']!=basket:
                continue
            key = r['rule']+r['bps']
            values = [float(x[key]) for x in w]
            m = [float(x['net']) for x in months if x['basket']==basket and x['rule']+x['bps']==key]
            if (len(m)!=47 or abs(sum(m)-float(r['net']))>.006
                or abs(sum(values)-float(r['net']))>.006
                or abs(sum(sorted(values)[:-5])-float(r['ex5']))>.006):
                raise ValueError((basket,key,sum(values),sum(m),r))
        delta = [float(x['pause7'])-float(x['veto7']) for x in w]
        rng = random.Random(2429)
        draws = []
        for _ in range(10000):
            starts = [rng.randrange(n) for _ in range((n+3)//4)]
            draws.append(sum(delta[(starts[i//4]+i%4)%n] for i in range(n)))
        q = quantiles(draws,n=100,method='inclusive')
        report.append([basket,n,sum(d!=0 for d in delta),round(sum(delta),2),
                       round(q[4],2),round(q[94],2)])
    with open('robust.csv','w',newline='') as f:
        csv.writer(f,lineterminator='\n').writerows(
            [['basket','weeks','different','delta','p05','p95']]+report)


if __name__=='__main__':
    run()
