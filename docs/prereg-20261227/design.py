"""Sample planning only. No market input, no order interface, no forward data."""
from math import comb
from fractions import Fraction
import csv,sys

MAX_DAYS=336

def require_n(n):
    if type(n) is not int or n<1:
        raise ValueError('positive integer required')

def rejection(n,k):
    """Minimum wins for one-sided sign test, null conditional win probability <= 1/2."""
    require_n(n)
    require_n(k)
    total=0
    for i in range(n,-1,-1):
        total+=comb(n,i)
        if total*20*k>2**n:
            return i+1

def power(n,wins):
    """Exact design probability for independent Bernoulli(13/20) days."""
    require_n(n)
    require_n(wins)
    return Fraction(sum(comb(n,j)*13**j*7**(n-j) for j in range(wins,n+1)),20**n)

def minimum(k):
    require_n(k)
    for n in range(50,MAX_DAYS+1):
        wins=rejection(n,k)
        prob=power(n,wins)
        if 5*prob>=4:
            return n,wins,prob
    return None

def plan(k, *, reconciled=False):
    if k is None or reconciled is not True:
        return {'state':'BLOCKED_UNCOUNTED','authorized':False}
    v=minimum(k)
    if v is None:
        return {'state':'INFEASIBLE','authorized':False}
    n,w,p=v
    return dict(state='PLANNING_ONLY',authorized=False,n=n,wins=w,
                sign_power=float(p),draws=max(10000,200*k))

if __name__=='__main__':
    out=csv.writer(sys.stdout,lineterminator='\n')
    out.writerow(['example_K','days','wins','sign_power','permutations','status'])
    for k in (1,2,10,100,500,1000,3000):
        v=plan(k,reconciled=True)
        out.writerow([k,v['n'],v['wins'],round(v['sign_power'],6),v['draws'],'illustration_only'])
