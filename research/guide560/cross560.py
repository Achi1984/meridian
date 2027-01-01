"""Optional rerun with the external agent references and archived inputs."""
from math import isclose
from prepare560 import prices,trend
from study560 import portfolios
import cost_ref
counts=[0,0]

def costs(r,amount,passive,gross,cost):
    e=r['limit'] if passive else r['entry']
    a,b=cost_ref.split(r['side'],e,r['exit'],r['funding'],amount,passive)
    assert isclose(a,gross,abs_tol=1e-10) and isclose(b,cost,abs_tol=1e-10)
    counts[0]+=1

def veto(bars,expected):
    assert veto_ref.veto(bars)==expected
    counts[1]+=1

list(portfolios(costs))
print('Costs',counts[0])
import veto_ref
trend(prices(),veto)
print('Signals',counts[1])
