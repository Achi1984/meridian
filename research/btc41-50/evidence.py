"""Reconcile published diagnostics only. No new signal selection."""
from pathlib import Path
from hashlib import sha256
import pandas as pd

def read(path,h):
    if sha256(Path(path).read_bytes()).hexdigest()!=h:
        raise ValueError('revised input '+path)
    return pd.read_csv(path)

c=read('../btc02-10/correlations.csv','d916b8efbfa6692a430016a6c1271894afdb560d8a25a3db51ca9ea25aeffb19')
r=read('../btc02-10/results.csv','65b3ae83368abdd11343c130015d5e3004aaa06514861e2eb00b2293f21a2c83')
y=read('../btc31-40/years.csv','a1df19bb22c36f36c5ef5d6849927f7157fec1db95a3d40225d4f2ce29f9a768')
p=read('../btc31-40/phase.csv','96b4241b33b2dbb55a1269dcefbfd5523766903dc90753cd04539ca5589149b0')
a=r.query("bp==11 and side=='both'")
v=y.query("bp==7 and arm=='up'")
z=p.query("bp==7 and btc20==1 and btc30=='positive'")
if len(c)!=18 or len(a)!=27 or len(v)!=5 or len(z)!=5 or not (a.pct<0).all():
    raise ValueError('coverage or result')
if v.n.sum()!=429 or not (v.without_best_pct<0).all():
    raise ValueError('year check')
c.groupby('minutes').agg(pairs=('symbol','size'),corr_min=('corr','min'),corr_max=('corr','max'),
    next_abs_max=('next_corr',lambda x:x.abs().max()),reverse_abs_max=('reverse_corr',lambda x:x.abs().max())).to_csv('lead.csv')
a.groupby('basket').agg(comparisons=('pct','size'),worst_pct=('pct','min'),best_pct=('pct','max')).to_csv('baskets.csv')
v[['year','n','pct','without_best_pct']].merge(z[['year','n','avg_bp']],on='year',validate='one_to_one',
    suffixes=('_up','_also_positive30')).to_csv('periods.csv',index=False)
