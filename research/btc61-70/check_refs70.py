"""Optional independent comparisons from #3549 and #3551."""
from math import isclose
from random import Random
import net_ref
import breach_ref
from stress import net, breach

rng=Random(3548)
for i in range(5000):
    a=rng.uniform(.05,3)
    x=(a,a*rng.uniform(.6,1.4),a*rng.uniform(-.003,.003),
       rng.choice((-1,1)),rng.choice((7,14)),rng.choice((3,5,10)))
    assert isclose(net(*x),net_ref.net(*x),rel_tol=0,abs_tol=1e-12)
    assert breach(*x)==breach_ref.breach(*x)
print('5000 net and 5000 stress checks passed')
