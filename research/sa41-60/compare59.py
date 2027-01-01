"""Supply reference folders from Claude and Copilot. Read-only."""
import sys
from itertools import product
from math import prod,isclose
import pandas as pd
from phase46 import classify
from algo51 import coverage
from re21 import path

def check(claude,copilot):
    sys.path[:0]=[claude,copilot]
    from phase import phasen
    from reference import coverage as independent
    df=pd.read_csv('daily.csv.gz')
    table=pd.read_csv('phases.csv')
    labels=cases=0
    for (era,cost,lag),g in df.groupby(['era','cost','lag']):
        ref=phasen(g.RE81.tolist())
        names=[None if x is None else ('up' if x[0]=='auf' else 'nonpositive')+
               ('_high' if x[1]=='hoch' else '_normal') for x in ref]
        if names!=classify(g.RE81).fillna('warmup').replace({'warmup':None}).tolist():
            raise ValueError('phase mismatch')
        labels+=len(names)-64
        dates=g.date.tolist()
        by_date=dict(zip(dates,names))
        fee=.001 if cost=='base' else .0025
        a,b=[path(dates,g[m].tolist(),fee) for m in ['RE134','RE81']]
        rows=table[(table.era==era)&(table.cost==cost)&(table.lag==lag)]
        for row in rows.itertuples():
            kept=[d for d in a if d==next(iter(a)) or by_date[d]!=row.phase]
            for arm,expected in [(a,row.omit134),(b,row.omit81)]:
                if not isclose(1000*prod(arm[d][3] for d in kept),expected,abs_tol=1e-7,rel_tol=0):
                    raise ValueError('omission mismatch')
            cases+=1
    n=0
    for states in product([(),(True,),(False,),(True,False)],repeat=5):
        seq=[(m,v) for m,vs in enumerate(states) for v in vs]
        actual=coverage(0,5,seq)
        ref=independent([dict(ms=m*60000,valid=v) for m,v in seq],0,300000)
        expected=dict(valid=len(ref['valid_minutes']),missing=len(ref['missing_minutes']),
                      explicit=len(ref['explicit_gap_minutes'])+len(ref['conflicting_minutes']),
                      longest=(ref['longest_gap'] or {'minutes':0})['minutes'])
        if expected!=actual:
            raise ValueError('coverage mismatch')
        n+=1
    print(labels,'labels',cases,'phase pairs',n,'gap patterns')

if __name__=='__main__':
    check(*sys.argv[1:])
