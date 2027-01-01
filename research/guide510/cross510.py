"""Optional: separately supplied reference implementations and Guide260 parts."""
from prepare510 import read,exits
from math import isclose
import rsi_ref
pairs=read('shorts.csv')
for r in pairs:
    x=rsi_ref.rsi([float(r['c'+str(i)]) for i in range(15)])
    assert isclose(x,float(r['rsi']),abs_tol=1e-10)
    assert (x<30)==(float(r['rsi'])<30)
print('RSI',len(pairs))

import lock_ref
n=0
def check(s,e,k,o,h,l,px):
    global n
    assert px==lock_ref.hit(s,e,k,o,h,l)
    n+=1

rows=list(exits(check))
assert len(rows)==1211
for new,old in zip(rows,read('exits.csv'),strict=True):
    assert list(map(float,old.values()))==new
print('Stops',n)
