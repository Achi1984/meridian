"""Seeded artificial grids only. Does not read historical data."""
from guard65 import simulate,require,CAP
from oracle65 import oracle
from random import Random
from collections import Counter
import json

def compare(args):
    record=simulate(*args)
    result=(record.order.lots,record.filled,record.value,record.fees)
    require(result==oracle(*args),'independent disagreement')
    return dict(status=record.status,planned=result[0],filled=result[1],cost=result[2]+result[3],fees=result[3])

def run():
    examples={
        'limit':(CAP,1000,10000,14,14,[(10000,2000)]),
        'jump':(CAP,1000,10000,14,7,[(11000,2000)]),
        'partial':(CAP,1000,10000,14,7,[(9999,25),(10000,15),(10001,5000)]),
        'empty':(CAP,1000,10000,14,7,[]),
        'micro':(1001399,1,10000,14,14,[(10000,1)]),
        'exact':(1001400,1,10000,14,14,[(10000,1)])}
    rng=Random(6501)
    counts=Counter()
    for i in range(50000):
        limit=rng.randint(10,100000)
        qty=rng.randint(1,4000)
        high=rng.choice([0,1,7,14,35,100,10000])
        rate=rng.randint(0,high)
        budget=rng.choice([CAP,rng.randint(0,CAP),0,1_000_000])
        prices=sorted(rng.sample(range(limit-9,limit+11),rng.randint(0,10)))
        book=[(p,rng.randint(1,300)) for p in prices]
        outcome=compare((budget,qty,limit,high,rate,book))
        counts[outcome['status']]+=1
    require(set(counts)=={'FULL','PARTIAL','EMPTY','BUDGET'},'missing coverage')
    return dict(examples={k:compare(v) for k,v in examples.items()},seed=6501,counts=dict(counts),
                matched=sum(counts.values()),state='OFFLINE_ONLY',release=False)
if __name__=='__main__':print(json.dumps(run(),indent=2))
