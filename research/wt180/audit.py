"""Supply the two pinned reference modules on PYTHONPATH."""
from report import markets,read,select
from run import BAR,stamp
from pathlib import Path
import json,itertools
from cost_ref import returns
from path_ref import path

def verify(rows):
    args=[(r['t']//BAR,r['exit']//BAR,r['btc'],r['prior']) for r in rows]
    assert [rows[i] for i in path(args)]==list(select(rows))

def main():
    count=n=0
    for s in markets:
        _,rows=read(s)
        verify(rows)
        count+=len(rows)
        for r in rows:
            if r['r'] is None: continue
            got=returns(r['p'],r['q'],r['d'],r['carry'])
            assert len(got)==3
            assert max(abs(x-y) for x,y in zip(got,(r['r'],r['z'],2*r['z']-r['r'])))<1e-12
            n+=1
    print(count,'path inputs',n,'net triples')
    prev=json.loads(Path('../wt150/ledger.json').read_text())
    old={stamp(2021,12,30)+r['j']*BAR:r for r in prev if r['s']=='SOL'}
    rows=read('SOL')[1]
    assert len(rows)==len(old)==701
    for r in rows:
        other=old[r['t']]
        assert r['d']==other['d'] and abs(r['btc']/r['prior']-1-other['btc'])<1e-12
        i,reason,g,h=other['active']
        assert stamp(2021,12,30)+i*BAR==r['exit'] and reason==r['status']
        assert all(x==y or abs(x-y)<1e-12 for x,y in [(g,r['r']),(h,r['z'])])
    for case in itertools.product(itertools.product([0,1,2],[99,100,101]),repeat=4):
        verify([dict(t=i*BAR,exit=(i+k)*BAR,btc=b,prior=100) for i,(k,b) in enumerate(case,1)])
    print('701 reconciled, 6561 path cases')
if __name__=='__main__':
    main()
