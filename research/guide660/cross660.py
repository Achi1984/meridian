"""Optional independent checks with separately retrieved references."""
from study660 import *
from prepare660 import collect
from math import isclose
import stress_ref
counts=[0,0,0]

def costs(r,amount,maker,expected):
    a=stress_ref.stress(r['side'],r['entry'],r['exit'],r['funding'],amount,maker)
    assert isclose(a,expected,abs_tol=1e-10)
    counts[0]+=1

d=trades()
list(lf(d,costs))
list(pf(d,costs))
print('Costs',counts[0],flush=True)

import neutral_ref

def timeline(bars,sig,accepted,end):
    events=[]
    for t,(s,neutral,*_) in sig.items():
        e=bars[t][1]
        stop=e*(1-.02*s)
        goal=e*(1+.06*s)
        # Last bar open at which an identical signal cannot re-enter.
        last=min(t+86400,end-1800)
        for u in range(t,last,1800):
            _,o,h,l,c=bars[u]
            if (l<=stop or h>=goal) if s==1 else (h>=stop or l<=goal):
                last=u
                break
        events.append((t,s,neutral,last))
    assert list(neutral_ref.entries(events))==accepted
    counts[1]+=len(events)
    counts[2]+=len(accepted)

collect(timeline)
print('Signals and entries',counts[1:])
