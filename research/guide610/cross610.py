"""Optional external checks, run after fetching archives."""
from study610 import gt
from prepare610 import rebuild
from math import isclose
import impact_ref
totals=[0,0]
def check(a,b,result):
    assert all(isclose(x,y,abs_tol=1e-10) for x,y in zip(impact_ref.impact(a,b),result,strict=True))
    totals[0]+=1

list(gt(check))
print('GT',totals[0])
import entry_ref

def signal(h,l,c,a,b,s):
    assert entry_ref.signal(h,l,c,float(a),float(b))==s
    totals[1]+=1

rebuild(signal)
print('Signals',totals[1])
