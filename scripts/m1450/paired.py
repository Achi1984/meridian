"""Exploratory paired 4-week sensitivity analysis. No strategy changes."""
import csv
from random import Random
from statistics import quantiles
from replay50 import write


def compare(rows):
    for basket in ('old','new'):
        group=[x for x in rows if x['basket']==basket]
        for rule in ('green7','avoid7'):
            rng=Random(2432)
            v=[float(x[rule])-float(x['pause7']) for x in group]
            n=len(v)
            draws=[]
            for _ in range(10000):
                starts=[rng.randrange(n) for _ in range((n+3)//4)]
                draws.append(sum(v[(starts[i//4]+i%4)%n] for i in range(n)))
            q=quantiles(draws,n=100,method='inclusive')
            yield dict(basket=basket,rule=rule,delta=round(sum(v),2),
                       p05=round(q[4],2),p95=round(q[94],2))


if __name__=='__main__':
    with open('weekly.csv') as f:
        write('paired',list(compare(list(csv.DictReader(f)))))
