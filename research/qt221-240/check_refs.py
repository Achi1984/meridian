"""Optional external checks, references from #3544 and Claude run 53160231874."""
from math import isclose
from random import Random
import ofiref
import vwap_ref
from pipeline import change, simulate

rng = Random(3540)
def quote():
    p = rng.randint(96,104)
    return p,rng.random()+1,p+2,rng.random()+1

for _ in range(1000):
    a,b = quote(),quote()
    assert isclose(change(a,b), ofiref.change(a,b), abs_tol=1e-12)
    asks = [(100+i,rng.uniform(.01,5)) for i in range(6)]
    bids = [(99-i,rng.uniform(.01,5)) for i in range(6)]
    for fee in (10,20):
        x,y = simulate(asks,bids,fee),vwap_ref.net(asks,bids,fee)
        assert (x is None and y is None) or isclose(x['net'],y,abs_tol=1e-12,rel_tol=0)
print('1000 OFI and 2000 VWAP comparisons passed')
