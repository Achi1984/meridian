"""Reconcile reduced first-contact sequences and all candidate occupancies."""
from csv import DictReader
import itertools,json
from pathlib import Path
from oracles.path270_ref import excursion
from oracles.hold270_ref import choose
from review270 import details

def verify_contacts():
    rows=details()
    trades=json.loads(Path('loss.json').read_text())['trades']
    assert len(rows)==len(trades)==11
    for r in trades:
        fav,adv=excursion(r['p'],r['d'],r['prices'])
        assert abs(fav-r['mfe'])<1e-12 and abs(adv-r['mae'])<1e-12
    n=0
    for d in (-1,1):
        for seq in itertools.product((98,99,100,101,102),repeat=4):
            fav,adv=excursion(100,d,list(seq))
            changes=[0]+[d*(x-100)/100 for x in seq]
            assert abs(fav-max(changes))<1e-12 and abs(adv+min(changes))<1e-12
            n+=1
    print(len(rows),'first contacts and',n,'boundary paths verified')

def verify_holds():
    with open('opportunities.csv') as f:raw=list(DictReader(f))
    for block,group in itertools.groupby(raw,key=lambda r:r['block']):
        group=list(group)
        kept=choose([(int(r['t']),int(r['exit'])) for r in group])
        assert kept==[i for i,r in enumerate(group) if int(r['accepted'])]
    print(len(raw),'opportunities verified')
if __name__=='__main__':
    verify_contacts()
    verify_holds()
