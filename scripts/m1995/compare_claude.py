"""Run with research/m1995_claude from PR 2659 on PYTHONPATH. Synthetic data only."""
from decimal import Decimal as D
from random import Random
from audit import cost, START, M
from cost_decomposition import decompose
rng=Random(1992)
worst=0
for i in range(10000):
    q=D(10*rng.randint(1,1000))
    x,y=[D(rng.randint(8000,20000))/100000 for _ in range(2)]
    tick=D('0.00001')
    buy=[(x,q/2),(x+tick*rng.randint(0,8),q/2)]
    sell=[(y,q/2),(y-tick*rng.randint(0,8),q/2)]
    rate=D(rng.randint(-100,100))/100000
    ib=(x-tick,x) if i%3 else None
    ob=(y,y+tick) if i%5 else None
    ref=decompose(buy,sell,[(rate,q*x)],ib,ob)
    e=START+5*M+1000
    z=START+241*M
    p=dict(signal=START,due=240,qty=float(q),entry=e,exit=z,ask=float(sum(a for a,b in buy)/2),
           bid=float(sum(a for a,b in sell)/2),events=[[START+60*M,float(x),float(rate)]],
           fees=float(ref.fees),funding=float(ref.funding),net=float(ref.net))
    books={t:dict(last=t,quote=t-200,bid=float(b[0]),ask=float(b[1])) for t,b in [(e,ib),(z,ob)] if b}
    result=cost(p,books)
    for k in ('fees','funding','net'):
        worst=max(worst,abs(result[k]-float(getattr(ref,k))))
    for side in ('entry','exit'):
        measured=result[side]
        expected=getattr(ref,side+'_slippage')
        assert (expected is None)==(measured is None)
        if measured:
            worst=max(worst,abs(measured['depth_usdt']+measured['half_spread_usdt']-float(expected)))
assert worst<1e-8
print('10000 comparisons passed, max absolute error in USDT',worst)
