"""Cross-check only on recorded cases. No order placement."""
import json,itertools
from pathlib import Path
from tape_ref import first_fill as oracle
from occupancy_ref import occupied
from run150 import first_fill


def check():
    tape=json.loads(Path('ledger.json').read_text())
    rows=[row for row in tape if row['s']=='ALGO']
    for row in rows:
        d,p,times=row['d'],row['limit'],row['evidence']
        assert oracle(d,p,times)==first_fill(d,p,times)==row['hit'],row
    n=0
    for d in (-1,1):
        for trials in itertools.product(list(itertools.product([99,100,101],[False,True])),repeat=5):
            prints=[(t,*a) for t,a in zip([999,1000,1001,899999,900000],trials)]
            assert oracle(d,100,prints)==first_fill(d,100,prints),prints
            n+=1
    print(len(rows),'historical',n,'boundary cases')
    for k,v in json.loads(Path('intervals.json').read_text()).items():
        print(k,occupied(v))
        assert occupied(v)==sum(b-a+1 for a,b in v)


if __name__=='__main__':
    check()
