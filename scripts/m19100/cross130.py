from random import Random
from phase130 import windows,phase
from phase_ref import phase as reference


def compare(pair):
    a,x=phase(*pair)
    b,y=reference(*pair)
    if a!=b or abs(x-y)>1e-12:
        raise ValueError((a,x,b,y))


if __name__=='__main__':
    data=windows()
    for pair in data.values():
        compare(pair)
    rng=Random(2697)
    for _ in range(10000):
        compare([[rng.gauss(0,.02) for _ in range(28)] for i in range(2)])
    print(len(data),'daily and 10000 synthetic cases matched')
