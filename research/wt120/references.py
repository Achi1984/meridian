"""Cross-check raw event-level classifications. Prerequisites in METHOD.md."""
from itertools import product
from pathlib import Path
import json
from pressure_ref import flags as reference
from passive_ref import fills as ref_fill
from study120 import flags, fills


def check():
    rows=json.loads(Path('inputs.json').read_text())
    for s,j,d,v0,b0,v1,b1,o0,o1,oi,fade,p,o,h,l,hit in rows:
        args=(d,v0,b0,v1,b1,o0,o1)
        assert reference(*args)==flags(*args)==(oi,fade),(s,j,args)
        assert ref_fill(-d,p,o,h,l)==fills(-d,p,o,h,l)==hit,(s,j)
    n=0
    for d,b0,b1,o0,o1 in product([-1,1],range(11),range(21),[1,2,None],[1,2,None]):
        args=(d,10,b0,20,b1,o0,o1)
        assert reference(*args)==flags(*args),args
        n+=1
    print(len(rows),'historical',n,'boundary cases')


if __name__=='__main__':
    check()
