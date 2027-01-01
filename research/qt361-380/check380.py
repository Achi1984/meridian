from random import Random
from wallet380 import run,combine
from budget_ref import combine as reference
run(reference)
rng=Random(3601)
for _ in range(1000):
    a,b=[[rng.uniform(-1,2) for _ in range(3)] for i in range(2)]
    if max(abs(x-y) for x,y in zip(combine(a,b),reference(a,b)))>1e-10:
        raise ValueError('different budget')
print('all historical reversals and 1000 synthetic cases passed')
