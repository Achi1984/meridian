"""Contrasts, with independent denominators for missing data."""
import pandas as pd

def run():
    pairs=pd.read_csv('pairs.csv')
    g=pd.read_csv('groups.csv')
    rows=[]
    for arm,flag in [('ALGO',pairs.symbol=='ALGO'),('external',pairs.symbol!='ALGO')]:
        p=pairs[flag]
        for feature in ['vol','oi','change','hour','pullback']:
            x=p[['win_'+feature,'loss_'+feature]].dropna()
            a,b=x.iloc[:,0],x.iloc[:,1]
            rows.append(dict(arm=arm,feature=feature,n=len(x),win=a.median(),loss=b.median(),
                             higher=(a>b).sum(),lower=(a<b).sum(),ties=(a==b).sum()))
    pd.DataFrame(rows).to_csv('contrast.csv',index=False,float_format='%.10g')
    g['arm']=g.symbol.where(g.symbol=='ALGO','external')
    z=g.groupby(['arm','cost','feature','value'])[['n','filled','wins','big','net']].sum()
    z.to_csv('aggregate.csv',float_format='%.10g')

if __name__=='__main__':
    run()
