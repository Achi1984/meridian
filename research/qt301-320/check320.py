import budget_ref
from random import Random
from math import isclose
from risk320 import read,account,samples

def compare(ref,returns,expected):
    if not isclose(budget_ref.evaluate(ref,returns),expected,abs_tol=1e-8,rel_tol=0):
        raise ValueError('different budget')

data=samples(read('../btc81-90/events90.csv'),read('../btc91-100/signals.csv'),
             read('../btc81-90/portfolios.csv'))
for bp in (11,22):
    for arm in ('hold','confirmed'):
        ref,returns=[[grid[bp]['hold'] for d,s,up,grid in data
                      if d.year==year and (arm=='hold' or up)] for year in (2025,2026)]
        compare(ref,returns,account(data,arm,bp)[0]['end_usdt'])
from wallet import weight
rng=Random(3569)
for i in range(500):
    hist=[rng.uniform(-1,1.05) for _ in range(rng.randrange(20,70))]
    returns=[rng.uniform(-1,1) for _ in range(5)]
    nav=1000
    for j,r in enumerate(returns):
        nav*=1+r*weight(hist+returns[:j])
    compare(hist,returns,nav)
print('4 historical and 500 synthetic account paths passed')
