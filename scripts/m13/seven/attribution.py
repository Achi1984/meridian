"""Descriptive decomposition at base sizes. No new parameter search."""
import pandas as pd

f=pd.read_csv('fills.csv')
for bp in [10,20]:
    a=f[(f.bp==bp)&(f['mode']=='base')].set_index(['coin','day'],verify_integrity=True)
    b=f[(f.bp==bp)&(f['mode']=='squeeze')].set_index(['coin','day'],verify_integrity=True)
    i=a.index.intersection(b.index)
    k=b.loc[i].query("reason=='squeeze'").index
    d=b.loc[k].net/b.loc[k].amount*a.loc[k].amount-a.loc[k].net
    extra=b.loc[b.index.difference(i)].net.sum()-a.loc[a.index.difference(i)].net.sum()
    print(bp,'common',len(i),'early',len(k),'better',sum(d>0),'savings',d[d>0].sum(),
          'cost',d[d<=0].sum(),'selection',extra,'size',b.net.sum()-a.net.sum()-extra-d.sum())
