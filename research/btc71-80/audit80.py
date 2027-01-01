"""Prespecified groups, descriptive concentration checks only."""
from pathlib import Path
import pandas as pd
import numpy as np

def audit():
    x=pd.read_csv('legs.csv')
    old=pd.read_csv('../btc02-10/results.csv').query("minutes==15 and side=='both'")
    new=pd.read_csv('results80.csv').query('side==0')
    info=pd.read_csv('events.csv').set_index('date')
    rows=[]
    for year,ref in [(2025,old),(2026,new)]:
        for rec in ref.itertuples():
            g=x[(x.year==year)&(x.lev==rec.lev)&(x.bp==rec.bp)]
            if rec.basket!='all':
                g=g[g.group==rec.basket]
            r=g.groupby('date').pnl.mean()*.01
            pct=100*((1+r).prod()-1)
            np.testing.assert_allclose(pct,rec.pct if year==2025 else rec.account_pct,atol=1e-6)
            rows.append(dict(year=year,basket=rec.basket,lev=rec.lev,bp=rec.bp,pct=pct,
                  best=r.idxmax(),without_best_pct=100*((1+r.drop(r.idxmax())).prod()-1)))
    pd.DataFrame(rows).to_csv('concentration.csv',index=False,float_format='%.9g')
    f=x.query('year==2026 and lev==3 and bp==11').copy()
    f['back_inside']=info.loc[f.date,'back_inside'].values
    f['net_bp']=f.pnl*10000/3
    for cat in ['symbol','back_inside']:
        f.groupby([cat,'group']).agg(legs=('date','size'),events=('date','nunique'),
            mean_net_bp=('net_bp','mean'),median_net_bp=('net_bp','median'),
            hits=('hit','sum')).to_csv(cat+'.csv',float_format='%.8g')

if __name__=='__main__':
    audit()
