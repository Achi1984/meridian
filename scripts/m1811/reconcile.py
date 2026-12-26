"""Accounting identity, descriptive only. No new rule or statistical test."""
from phase import read,guard,H
import numpy as np
import pandas as pd
guard()
x=read('panel.csv')
rows=[]
for h in H:
    z=read(f'{h}/ledger18.csv')
    for (b,s,c),g in z.groupby(['block','s','cost']):
        q=g.pivot(index='id',columns='rule',values='pnl')
        paused=x[x.h==h].set_index('id').pause.reindex(q.index)
        assert not paused.isna().any()
        direct=q[0].notna() & paused
        lost=q[0].notna() & ~paused & q[2].isna()
        new=q[0].isna() & q[2].notna()
        both=q[0].notna() & q[2].notna()
        values=[-q.loc[direct,0].sum(),-q.loc[lost,0].sum(),q.loc[new,2].sum(),(q.loc[both,2]-q.loc[both,0]).sum()]
        delta=q[2].sum()-q[0].sum()
        assert not q.loc[direct,2].notna().any() and np.isclose(sum(values),delta)
        rows.append([h,b,s,c,*[i.sum() for i in [direct,lost,new,both]],*values,delta])
guard()
pd.DataFrame(rows,columns='h block s cost n_direct n_lost n_new n_both direct lost new shared delta'.split()).to_csv('bridge.csv',index=False)
