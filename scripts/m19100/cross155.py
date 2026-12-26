"""Use Claude ref155 on PYTHONPATH after study155."""
import csv
from itertools import product
from pathlib import Path
from history import guard
from study155 import decision
from ref155 import decision as reference


def check():
    guard()
    cases=list(product(('bear','bull','sideways'),(None,60,120,180),(False,True),(False,True)))
    with Path('signals155.csv').open() as f:
        for r in csv.DictReader(f):
            guard(int(r['entry']))
            cases.append((r['phase'],int(r['first']) if r['first'] else None,
                          r['strong']=='True',r['half']=='True'))
    for c in cases:
        for rule in (151,152,153):
            if decision(*c,rule)!=reference(*c,rule):
                raise ValueError(c)
    print(len(cases)*3,'matches')


if __name__=='__main__':
    check()
