"""Recompute #2335 hold and fixed comparators from the original frozen cases."""
import pandas as pd
import numpy as np
from pathlib import Path
import sys
a=pd.read_csv('ledger.csv')
source=Path(sys.argv[1])
b=pd.concat([pd.read_csv(source/f'cases{i}.csv') for i in range(2)])
b=b[b.error.isna()].reset_index(drop=True)
b['fixed']=100*(1-b[['o','n']].assign(bound=b.x*1.1).max(axis=1)/b.x)+b.earned
b.fixed-=.1*(1+b[['o','n']].assign(bound=b.x*1.1).max(axis=1)/b.x)
b.loc[b.m.isna(),'fixed']=b.short
for rule,k in [('hold','short'),('fixed','fixed')]:
    rows=a[a.rule==rule].merge(b,on=['coin','day'],validate='one_to_one')
    assert len(rows)==len(b)==549 and np.max(abs(rows.net-rows[k]))<1e-6
print('549 paired cases match both reference rules')
