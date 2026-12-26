"""Reconcile the M19.131–133 gates against Claude's independent Python reference."""
from random import Random
from pathlib import Path
import ref135
from research135 import flags,resolve
from filters125 import cases
from switch130 import BEGIN


def check(args):
    if flags(*args)!=ref135.flags(*args):
        raise ValueError('signal mismatch')


if __name__=='__main__':
    args,_=resolve([t for t in cases() if t>=BEGIN],Path('/tmp'))
    for v in args.values():
        check(v)
    rng=Random(2702)
    for i in range(10000):
        a,b=rng.randint(1,100),rng.randint(1,100)
        prev,now=([rng.choice([-1.,0.,1.]) for _ in range(5)] for _ in range(2))
        check((a,rng.randint(0,a),b,rng.randint(0,b),rng.choice([-1.,0.,1.]),
              rng.choice([None,1.,2.,3.]),rng.choice([None,1.,2.,3.]),prev,now))
    print(len(args),'real and 10000 synthetic signal vectors matched')
