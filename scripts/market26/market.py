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
q=e[['id','day','b']].join(z,on='day')
assert np.isfinite(q.drop(columns='day')).all().all()
guard();q.drop(columns=['day','b']).to_csv('data.csv',index=False)
u=q.drop_duplicates('day').drop(columns='id')
print(u.groupby('b').supply.agg(['min','median','max','size']))
print(u.groupby('b').mean(numeric_only=True))
print('missing endpoints',int((basket.notna()&ret.isna()).loc[u.day].sum().sum()))
print('early ends',(ret.loc[u.day].notna().any()&x[ret.columns].iloc[-1].isna()).sum())
guard();u.to_csv('days.csv',index=False)
guard()
f=Path('../audited25/ledger.csv') if Path('../audited25/ledger.csv').exists() else Path('../m1825/ledger.csv')
guard()
if f.exists():
 a=read(f).query('lag==0 and rule==1 and c==1').merge(q,on=['id','b'],validate='1:1').drop_duplicates('day')
 print(a.groupby('b')[['supply','breadth','rotation','dispersion']].mean())
 print(a.groupby('b').supply.agg(['size','min','max']))
