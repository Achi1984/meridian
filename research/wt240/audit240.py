"""Recorded paths and deterministic bounds against independently written oracles."""
import json
from validate import START,Path,clock,complete
from oracles.clock_ref import clock as reference
from oracles.coverage_ref import complete as covered
from itertools import product

def audit():
    spans=json.loads(Path('live.json').read_text())['intervals']
    if spans:
        a,b=spans[0][0],spans[-1][1]
        assert complete(a,b,spans)==covered(a,b,spans)
    options=[(a,b) for a in range(5) for b in range(a+1,6)]
    for s in product(options,repeat=3):
        assert complete(1,4,s)==covered(1,4,list(s))
    print(len(options)**3,'coverage cases')
    n=0
    for digest,rows in json.loads(Path('hours.json').read_text()).values():
        if digest:
            for t,e,rx,d in rows:
                assert reference(t,rx)==clock(t,rx)
                n+=1
    print(n,'recorded clock cases')
    for t,rx in product(range(START-1500,START+1500,25),repeat=2):
        assert reference(t,rx)==clock(t,rx)
    print(14400,'synthetic clock cases')
if __name__=='__main__':audit()
