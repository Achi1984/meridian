"""Check historical and synthetic schedules using Claude's ref165 on PYTHONPATH."""
from pathlib import Path
import csv
from itertools import product
from history import guard
from study165 import decision,schedule
from ref165 import schedule as reference


def check():
    guard()
    bases=((None,0),(60,1),(120,1),(180,1),(120,.5))
    cases=list(product(bases,(None,60,120,180),(True,False),(True,False)))
    with Path('signals165.csv').open() as f:
        for r in csv.DictReader(f):
            guard(int(r['entry']))
            k=int(r['first']) if r['first'] else None
            b=decision(r['phase'],k,r['strong']=='True',r['half']=='True',153)
            cases.append((b,k,r['p']=='True',r['fade']=='True'))
    for args in cases:
        for rule in ('P','fade','both'):
            if schedule(*args,rule)!=reference(*args,rule):
                raise ValueError((args,rule))
    print(3*len(cases),'matched')


if __name__=='__main__':
    check()
