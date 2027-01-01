"""Run with the two reviewed *reference* modules on PYTHONPATH."""
from itertools import product
from signals import cascade, failure
from cascade_ref import cascade as copilot
from failure_ref import failure as claude


def main():
    events=list(product([0,1,2,58,59,60,61,119,120],[-1,1]))
    for mask in range(1<<len(events)):
        e=[x for i,x in enumerate(events) if mask>>i&1]
        assert copilot(e)==cascade(e[::-1]*2),e
    n=0
    for length in range(6):
        for closes in product([9,10,11,12,13],repeat=length):
            for d in (-1,1):
                args=list(closes),10,12,d
                assert failure(*args)==claude(*args),args
                n+=1
    print('Kaskaden',mask+1,'Rückkehr',n)


if __name__=='__main__':
    main()
