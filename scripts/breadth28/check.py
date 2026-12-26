from datetime import datetime
from zoneinfo import ZoneInfo
import pandas as pd,numpy as np
def guard():
 if datetime.now(ZoneInfo('Europe/Vienna')).year>=2027:raise SystemExit(2)
def read(p):
 guard();return pd.read_csv(p,float_precision='round_trip')
a=read('days.csv')
q=read('../market26/days.csv')
e=read('../audited25/events.csv').query('phase==3')
l=read('../audited25/ledger.csv').query('c==1 and rule==1 and lag==0').merge(e,on='id',validate='1:1')
assert len(a)==e.day.nunique()==852
x=a.merge(q,on='day',validate='1:1')
assert len(x)==len(a)
for c in ['supply','breadth','rotation','dispersion']:
 np.testing.assert_allclose(x[c+'_x'],x[c+'_y'],atol=1e-14)
z=l.merge(a,on='day',validate='m:1')
assert len(l)==len(z)
z['group']=z.day.str[:4].astype(int).clip(lower=2024)
for h in (1,4,12,24,72):
 s=str(h)
 assert a['n'+s].between(1,a.supply).all()
 if h>=24:np.testing.assert_equal(a['n'+s].values,a.supply.values)
 for c in ['n','speed','accel','b']:
  assert np.isfinite(a[c+s]).all()
 z['cov'+s]=z['n'+s]/z.supply
print(z.groupby('group').day.agg(['size','nunique']))
print(z.groupby('group')[['breadth','speed24','accel24','volume','btcshare','altret','cov1','cov4','cov12']].mean().T)
print(z.groupby('group')[['cov1','cov4','cov12']].min().T)
