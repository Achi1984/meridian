"""Descriptive concentration check, by UTC entry date."""
import pandas as pd

d=pd.read_csv('partials.csv',parse_dates=['start'])
out=[]
for (year,cost),g in d.groupby([d.start.dt.year,'cost']):
    if g.partial.isna().any():
        raise ValueError('incomplete')
    z=g.groupby(g.start.dt.date).partial.sum()
    out.append(dict(year=year,cost=cost,best=z.idxmax(),amount=z.max(),rest=z.sum()-z.max()))
pd.DataFrame(out).to_csv('days.csv',index=False,float_format='%.10g')
