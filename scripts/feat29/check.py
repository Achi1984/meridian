from datetime import datetime
from zoneinfo import ZoneInfo
import pandas as pd,numpy as np
def guard():
 if datetime.now(ZoneInfo('Europe/Vienna')).year>=2027:raise SystemExit(2)
def read(p):
 guard();return pd.read_csv(p,float_precision='round_trip')
q=read('data.csv')
e=read('../audited25/events.csv')
assert len(q)==15278*5 and not q.duplicated(['id','h']).any()
print('missing',q.isna().sum().to_dict())
q=q.merge(e,on='id',validate='m:1')
print(q[q.prev.isna()][['id','h','coin','day','yes']])
m=q[q.phase==3].merge(read('../breadth28/days.csv'),on='day',validate='m:1')
for h,u in m.groupby('h'):
 np.testing.assert_allclose(u.breadth_x,u['b'+str(h)])
 np.testing.assert_allclose((u.breadth_x-u.prior)/h,u['speed'+str(h)])
 np.testing.assert_allclose(u.accel,u['accel'+str(h)])
 if h==24:np.testing.assert_allclose(u.market,u.altret)
c=read('coverage.csv')
assert (c.n_market>=c.n_breadth).all()
c['market_coverage']=c.n_market/c.supply
c['breadth_coverage']=c.n_breadth/c.supply
print(c.groupby('h')[['market_coverage','breadth_coverage']].agg(['min','mean','max']))
l=q[q.yes==1].merge(c,on=['day','h'],validate='m:1')
print(l.groupby(['h',l.day.str[:4]])[['market_coverage','breadth_coverage']].mean())
print(l.groupby('h').size())
print(c.groupby('h').supply.size())
print('all ok')
