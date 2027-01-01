"""Optional external checks, run after study90 with both reference files on PYTHONPATH."""
from random import Random
import confirm_ref
import trail_ref
import study90 as study

counts=[0,0]
local_confirm,local_exit=study.confirm,study.exit_index


def compare_flow(side,threshold,price,quote,buy):
    x=local_confirm(side,threshold,price,quote,buy)
    if x!=confirm_ref.confirm(int(side),float(threshold),float(price),float(quote),float(buy)):
        raise ValueError('confirmation')
    counts[0]+=1
    return x


def compare_exit(path):
    x=local_exit(path)
    if x!=trail_ref.exit_index(list(map(float,path))):
        raise ValueError('exit')
    counts[1]+=1
    return x


if __name__=='__main__':
    rng=Random(3561)
    for i in range(1000):
        compare_flow(rng.choice([-1,1]),100,rng.randint(80,120),100,rng.randint(0,100))
        compare_exit([rng.randint(-10,10)/100 for _ in range(90)])
    print('synthetic',counts)
    counts[:]=[0,0]
    study.confirm=compare_flow
    study.exit_index=compare_exit
    for year in study.SOURCES:
        study.annual(year)
    print('historical',counts)
