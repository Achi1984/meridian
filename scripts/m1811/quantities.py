"""Accounting diagnostic only. Hold original fills and units fixed, compare with full double-cost runs."""
from phase import read,guard,H
import numpy as np
import pandas as pd

def audit():
    guard()
    out=[]
    x=read('../v44/events18.csv').set_index('id')
    for h in H:
        for (b,s,r),q in read(str(h)+'/ledger18.csv').groupby(['block','s','rule']):
            v=q.pivot(index='id',columns='cost',values=['amt','pnl'])
            tag='L' if s==1 else 'S'
            common=v.dropna()
            diffs=[]
            for k in (1,2):
                net=v.pnl[k]/v.amt[k]
                observed=x.loc[v.index,tag if k==1 else tag+'2']
                diffs.append(int(((net-observed).abs()>1e-8).sum()))
            fixed=v.pnl[1].sum()+(v.amt[1]*(x.loc[v.index,tag+'2']-x.loc[v.index,tag])).sum()
            if diffs[0]:fixed=np.nan
            out.append((b,h,s,r,v.amt[1].count(),v.amt[2].count(),len(common),
                ((common.amt[1]-common.amt[2]).abs()>1e-7).sum(),*diffs,v.pnl[1].sum(),fixed,v.pnl[2].sum()))
    result=pd.DataFrame(out,columns='block h s rule n1 n2 shared changed_units other_fills_1 other_fills_2 net fixed_units full_double'.split())
    assert len(result)==60 and (result.fixed_units.dropna()<=result.loc[result.fixed_units.notna(),'net']+1e-7).all()
    result.to_csv('sizes.csv',index=False)
    print(result.query('h==4 and s==-1 and rule==2').round(3).to_string(index=False))

if __name__=='__main__':audit()
