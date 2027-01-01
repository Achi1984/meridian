"""Post-hoc sensitivity only. Fractional volume is not a fill probability."""
import pandas as pd
a=pd.read_csv('fills.csv',parse_dates=['start'])
out=[]
for k,g in a.groupby('cost'):
    z=g.dropna(subset=['qualified'])
    for name,p in [('strict',z.strict),('volume_fraction',z.maker*(z.sales_usdt/1000).clip(0,1))]:
        days=p.groupby(z.start.dt.date).sum()
        out.append(dict(cost=k,model=name,n=len(z),total=p.sum(),depth_only=p[z.depth].sum(),
             no_three=p.sum()-p.nlargest(3).sum(),no_sep=p[z.start.dt.month!=9].sum(),
             no_two_days=p.sum()-days.nlargest(2).sum(),best_day=days.idxmax(),best=days.max()))
pd.DataFrame(out).to_csv('fragility.csv',index=False,float_format='%.10g')
