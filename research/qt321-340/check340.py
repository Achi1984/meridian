"""Cross-check each eligible decision against the independent implementation."""
from math import isclose
from random import Random
from path_ref import replay
from study340 import account,load
from wallet import weight


def check(hist,rs,actual):
    expected=replay(hist[:],rs[:])
    if len(actual)!=len(expected):
        raise ValueError('path length')
    for (w,x),(v,y) in zip(actual,expected):
        if abs(w-v)>1e-10 or not isclose(x,y,abs_tol=1e-8,rel_tol=0):
            raise ValueError('different decision')


_,data=load()
for bp in (11,22):
    for arm in ('hold','confirmed'):
        h,r=[[g[bp]['hold'] for d,s,down,g in data if d.year==year and
              (down or arm=='hold')] for year in (2025,2026)]
        rows=account(data,arm,bp)[1]
        check(h,r,[(row['weight'],row['equity']) for row in rows if row['reason']!='filter'])
rng=Random(3576)
for i in range(500):
    h=[rng.uniform(-1,1.05) for _ in range(rng.randrange(20,70))]
    r=[rng.uniform(-1,1) for _ in range(5)]
    nav=1000
    actual=[]
    for j,x in enumerate(r):
        w=weight(h+r[:j])
        nav*=1+w*x
        actual.append((w,nav))
    check(h,r,actual)
print('4 historical and 500 synthetic paths passed')
