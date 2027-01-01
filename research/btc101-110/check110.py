from audit110 import peak,windows
from burst_ref import peak as reference
from random import Random

def check(x):
    expected=reference(x[:])
    if expected!=peak(x):
        raise ValueError('different peak')

rng=Random(3575)
for day,rows in windows():
    for x in rows.values():
        check(x)
for i in range(1000):
    check([rng.randrange(900) for _ in range(rng.randrange(200))])
print('70 side windows and 1000 synthetic lists passed')
