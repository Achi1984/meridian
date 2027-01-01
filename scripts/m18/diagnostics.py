"""Descriptive only. No added trading decisions or significance tests."""
from study import read,week,guard
import numpy as np
import pandas as pd

def diagnose():
    q=read('events18.csv',parse_dates=['day']).merge(read('../m18oi/oi.csv'),on='id',how='left',validate='1:1')
    q['wk']=week(q)
    l=read('ledger18.csv').merge(q,on=['id','block'],validate='m:1').query('cost==1 and rule==0')
    j=read('../m18m15/trades.csv',parse_dates=['day']).merge(read('market.csv',parse_dates=['day']),on='day',validate='m:1')
    j['wk']=week(j);j['block']=(j.day.dt.year>=2024).astype(int);j['F']=j['oi']=np.nan
    l['strategy']=np.where(l.s==1,'Long','Short')
    z=[]
    for (name,b),g in pd.concat([l,j]).groupby(['strategy','block']):
        w=g.groupby('wk').pnl.sum()
        for tag,ix in [('best',w.nlargest(5).index),('worst',w.nsmallest(5).index),
                       ('other',w.drop(index=w.nlargest(5).index.union(w.nsmallest(5).index)).index)]:
            v=g[g.wk.isin(ix)]
            means=v.groupby('wk')[['B','V','R','C','E','F','oi']].mean()
            z.append([name,b,tag,len(ix),len(v),v.pnl.sum(),v.oi.count(),*means.mean().tolist()])
    tails=pd.DataFrame(z,columns='strategy block tail weeks n net oi_n B V R C E F O'.split())
    tails.to_csv('tails.csv',index=False)
    # Use original calendar at daily level, not weighted by signal count
    h=read('../m18liq/liq.csv',parse_dates=['day']).query('complete==1')
    y=q.groupby(['day','block']).agg(n=('id','size'),L=('L','mean'),S=('S','mean')).reset_index()
    v=h.merge(y,on='day',validate='1:1')
    assert len(v)==44 and v.n.sum()==536 and v.day.dt.day.eq(3).all()
    v['sell_share']=v.sell/v.notional
    rows=[]
    for b,g in v.groupby('block'):
        for field in ('notional','sell_share'):
            rows.append([b,field,len(g),g.n.sum(),g[field].median(),*(g[field].rank().corr(g[s].rank()) for s in ['L','S'])])
    pd.DataFrame(rows,columns='block measure days signals median rhoL rhoS'.split()).to_csv('liquidations.csv',index=False)
    q.groupby(['block','band']).agg(signals=('id','size'),oi=('oi','count'),funding=('F','count'),ended=('gone','sum')).to_csv('coverage.csv')
    print(tails[tails.strategy=='Short'].round(4).to_string(index=False))
if __name__=='__main__':guard();diagnose()
