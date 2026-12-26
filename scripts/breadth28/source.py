"""Historical USD-M turnover universe before rank cutoff, no present-day whitelist."""
from datetime import datetime
from zoneinfo import ZoneInfo
from pathlib import Path
import numpy as np,pandas as pd,sys
def guard():
 if datetime.now(ZoneInfo('Europe/Vienna')).year>=2027:raise SystemExit('closed')
def read(p,**kw):
 guard();return pd.read_csv(p,**kw)
guard()
sys.path.insert(0,'../v44/src')
from select30 import EXCLUDED
guard()
e=read('../audited25/events.csv' if Path('../audited25/events.csv').exists() else '../m1825/events.csv',parse_dates=['day'])
assert len(e)==15278 and e.id.is_unique and e.day.between('2021-12-01','2026-11-24').all()
d=pd.concat([read(f'../v44/src/days{i}.csv',names=['c','day','open','close','volume']) for i in range(8)])
d=d[(d.day!='missing')&d.c.str.endswith('USDT')].drop_duplicates()
d.day=pd.to_datetime(d.day)
assert d.day.max()<=pd.Timestamp('2026-11-30')
d=d.set_index(['day','c']).astype(float)
x=d.open.unstack().reindex(pd.date_range('2021-09-01','2026-11-30'))
guard()
pd.testing.assert_frame_equal(x,pd.read_pickle('../v44/x'))
v=d.volume.unstack().reindex_like(x)
r=x.where(x>0).pct_change(fill_method=None).shift(1)
basket=v.where(v>0).rolling(7).sum().shift(2).drop(columns=[c for c in x if c[:-4] in EXCLUDED])
ret=r[basket.columns].where(basket.notna())
z=pd.DataFrame(dict(supply=ret.count(axis=1),breadth=(ret>0).sum(axis=1)/ret.count(axis=1).replace(0,np.nan),rotation=ret.mean(axis=1)-r.BTCUSDT,dispersion=ret.std(axis=1,ddof=0)))
rank=basket.rank(axis=1,ascending=False,method='first')
rk=rank.values[rank.index.get_indexer(e.day),rank.columns.get_indexer(e.coin)]
np.testing.assert_equal(rk,read('../v44/beta.csv').rk.to_numpy()[e.id])
days=pd.DatetimeIndex(e.loc[e.phase==3,'day'].drop_duplicates().sort_values())
allow=ret.loc[days].notna()
d1=v.shift(2).loc[days];d2=v.shift(3).loc[days]
vol=d1.where(allow).sum(axis=1)
tab=z.loc[days,['supply','breadth','rotation','dispersion']].copy()
tab['volume']=vol/d2.where(allow).sum(axis=1)-1
tab['btcshare']=d1.BTCUSDT/(vol+d1.BTCUSDT+d1.ETHUSDT)
tab['altret']=ret.loc[days].mean(axis=1)
tab['btc24']=r.loc[days].BTCUSDT
tab['vol_usdt']=vol
tab.index.name='day'
def measure(h,rs):
 mask=allow.to_numpy().copy()
 for a in rs:mask &= np.isfinite(a)
 n=mask.sum(axis=1)
 b0,b1,b2=[((a>0)&mask).sum(axis=1)/np.where(n>0,n,np.nan) for a in rs]
 tab[f'n{h}']=n
 tab[f'b{h}']=b0
 tab[f'speed{h}']=(b0-b1)/h
 tab[f'accel{h}']=(b0-2*b1+b2)/h**2
for h in (24,72):
 measure(h,[r[allow.columns].shift(k*h//24).loc[days].values for k in range(3)])
guard();tab.to_csv('daily.csv')
if __name__=='__main__':
 guard();print(len(tab),tab[['supply','n24','n72']].describe())
 todo=set()
 di,si=allow.values.nonzero()
 for i in [2,3]:
  todo.update(zip(allow.columns[si],(days-pd.Timedelta(days=i)).strftime('%Y-%m')[di]))
 guard();pd.DataFrame(sorted(todo),columns=['c','month']).to_csv('todo.csv',index=False)
