"""Cross-check synthetic cases and every actual weight request."""
from pathlib import Path
from random import Random
import sys
import portfolio120
from weights import weights

original = portfolio120.weights
count = 0


def compare(a,b):
    global count
    u,v = original(a,b),weights(a,b)
    if max(abs(x-y) for x,y in zip(u,v))>1e-10:
        raise ValueError((u,v))
    count += 1
    return u


if __name__=='__main__':
    rng = Random(2684)
    for i in range(10000):
        a,b = [[rng.gauss(0,1) for _ in range(i%31)] for _ in range(2)]
        compare(a,b)
    portfolio120.weights = compare
    portfolio120.run(Path(sys.argv[1]))
    print('10000 synthetic and',count-10000,'historical calls verified')
