"""Accounting refinements only. No new tests."""
from stat21 import read,np,guard
x=read('attribution.csv')
k=['b','s','c','mode','phase']
ph=read('stress.csv')
assert len(ph)==96
q=x.merge(ph,on=k,validate='1:1')
np.testing.assert_allclose(q.pnl,q.net,atol=1e-8)
assert (q.nominal_days<=q.nomdays+1e-6).all()
total=ph.groupby(k[:-1]).nominal_days.sum().reset_index().assign(phase=0)
import pandas as pd
x=x.merge(pd.concat([ph[k+['nominal_days']],total]),on=k,validate='1:1')
x['pool']=x['mean']*x.turnover
x['day_weight']=(x.mean_day-x['mean'])*x.turnover
x['exposure']=x.quality-x.mean_day*x.turnover
x['seat_hours']=24*x.days
x['start_hours']=24*x.nomdays
x['adjusted_hours']=24*x.nominal_days
assert np.allclose(x.pool+x.day_weight+x.exposure+x.selection+x.size_effect+x.exit_effect,x.pnl,atol=1e-7)
guard()
x[k+'pool day_weight exposure selection size_effect exit_effect pnl seat_hours start_hours adjusted_hours'.split()].to_csv('contributions.csv',index=False,float_format='%.12g')
print(q.query("s<0 and c==1 and mode=='A'")[['b','phase','net','no5','no10','both','nominal_days']])
