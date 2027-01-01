"""Pass the independent Claude and Copilot directories as arguments."""
from decimal import Decimal as D
from itertools import product
from math import isclose
import sys
from risk36 import sizing
from luck39 import run


def compare(claude,copilot):
    sys.path[:0]=[claude,copilot]
    from sa40_reference import p_at_least_exact,p_any_success,summary
    from position_size import long_position_size
    sim=run()
    p=p_at_least_exact()
    for n in (1,10000):
        if not isclose(float(p_any_success(p,n))*100,sim['family_prob_pct'][str(n)],abs_tol=1e-10):
            raise ValueError('probability')
    for key in ['first','second']:
        r=sim[key]
        ref=summary(r['wins'])
        if not (isclose(r['sharpe'],ref['sharpe_annualized']) and
                isclose(r['return_pct'],100*ref['compounded_return'])):
            raise ValueError('simulation')
    checks=0
    for start,day,peak,price,cost,busy in product([1000,10000],[0,9,10,11],[0,99,100,101],
                                                  [10,100,1000],[0,.1,1],[True,False]):
        if day>peak:
            continue
        e=D(start)*(1-D(peak)/1000)
        base=e/(1-D(day)/1000)
        actual=sizing(e,base,start,price,price-1,cost,busy)
        ref=long_position_size(e,price,price-1,cost,day/1000,peak/1000,busy)
        if actual!=ref:
            raise ValueError((actual,ref,e,day,peak))
        checks+=1
    print('Simulation confirmed, sizing comparisons',checks)

if __name__=='__main__':
    compare(*sys.argv[1:])
