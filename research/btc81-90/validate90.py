"""Reconcile fixed portfolios with earlier annual controls and event diagnostics."""
import numpy as np
import pandas as pd

c=pd.read_csv('comparison.csv')
for year,path in [(2025,'../btc02-10/results.csv'),(2026,'../btc71-80/results80.csv')]:
    past=pd.read_csv(path)
    for r in c.query('year==@year').itertuples():
        arm=past[(past.lev==3)&(past.bp==r.bp)]
        if year==2025:
            arm=arm[(arm.minutes==15)&(arm.side.astype(str)==(str(r.side) if r.side else 'both'))]
            col='pct'
        else:
            arm=arm[arm.side==r.side]
            col='account_pct'
        for basket,now in [('lag',r.lag),('strong',r.hold)]:
            np.testing.assert_allclose(arm.loc[arm.basket==basket,col].item(),now,atol=1e-6)
events=pd.read_csv('events90.csv')
x=pd.read_csv('portfolios.csv')
valid=events[events.reason=='observed']
for bp in [11,22]:
    z=x[x.bp==bp]
    for k in ['date','side','confirmed']:
        np.testing.assert_array_equal(valid[k].values,z[k].values)
print('24 historical returns and paired event schedules reconciled')
