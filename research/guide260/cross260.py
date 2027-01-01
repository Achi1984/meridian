"""Optional arithmetic checks against the two agents' reference implementations."""
import study260 as s
import kref,wref
from math import isclose

raw=s.fraction
checks=0


def compare(xs):
    global checks
    value=raw(xs)
    assert isclose(value,kref.fraction(xs),abs_tol=1e-10)
    checks+=1
    return value


if __name__=='__main__':
    rows=s.signals(s.panels()[0])
    _,events=s.windows()
    for r in rows:
        t,d=r['start'],r['side']
        assert s.block(t,d,events)==wref.block(t,d,list(events.items()))
    s.fraction=compare
    list(s.pf(rows,events))
    print(len(rows),'warning checks and',checks,'Kelly checks')
