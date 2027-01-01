from random import Random
from portfolio_ref import fraction
from portfolio360 import main,weight

main(fraction)
rng=Random(3588)
for i in range(500):
    x=[[rng.uniform(-1,1.05) for _ in range(3)] for j in range(rng.randrange(20,70))]
    if abs(weight([sum(r)/3 for r in x])-fraction(x))>1e-10:
        raise ValueError(i)
print('six accounts and 500 synthetic histories passed')
