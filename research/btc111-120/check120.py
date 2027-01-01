from path120 import paths,state
from state_ref import classify
from random import Random

def check(s,b,p):
    if state(s,b,p)!=classify(s,b,list(p)):
        raise ValueError('state mismatch')

for r,_,_,p in paths():
    check(r.side,r.threshold,p)
rng=Random(3587)
for i in range(1000):
    check(rng.choice([-1,1]),100,[rng.randint(97,103) for _ in range(rng.randint(1,30))])
print('488 historical and 1000 synthetic paths passed')
