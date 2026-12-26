"""Aggregate the original ten peers. No imputation, backfilling, or re-ranking."""
from datetime import datetime
from zoneinfo import ZoneInfo
import pandas as pd,numpy as np,sys
def guard():
 if datetime.now(ZoneInfo("Europe/Vienna")).year>=2027:raise SystemExit(2)
def read(p,**kw):
 guard();return pd.read_csv(p,**kw)
a=read('audit.csv',parse_dates=['day'])
assert a.id.is_unique and a.day.between('2021-12-01','2026-11-24').all()
e=read('../audited25/events.csv',parse_dates=['day'])
pcols=[f'p{i}' for i in range(10)]
rows=[]
for h in (24,72,1,4,12):
 guard()
 z=pd.read_pickle(f'../feat29/ret{h}.pkl')
 assert z.index.is_unique and z.columns.is_unique
 d=z.index.get_indexer(a.day)
 assert min(d)>=0
 ix=z.columns.get_indexer(a[pcols].values.ravel()).reshape(-1,10)
 assert (ix[a.n>=10]>=0).all()
 v=z.to_numpy()[d[:,None],ix]
 v[ix<0]=np.nan
 n=np.isfinite(v).sum(axis=1)
 r=v.mean(axis=1)
 assert (np.isfinite(r)==(n==10)).all()
 i=z.columns.get_indexer(a.coin)
 assert min(i)>=0
 q=a[['id']].assign(h=h,peer=r,n=n,coin_ok=np.isfinite(z.to_numpy()[d,i]))
 rows.append(q)
 out=pd.concat(rows)
 print(h,q.peer.count(),int((q.coin_ok&q.peer.notna()).sum()),flush=True)
assert len(out)==15278*5 and not out.duplicated(['id','h']).any()
guard();out[['id','h','peer']].sort_values(['id','h']).to_csv('data.csv',index=False)
u=e.merge(out,on='id',validate='1:m')
u['both']=u.coin_ok&u.peer.notna()
u['period']=u.day.dt.year.clip(lower=2024)
g=u.groupby(['period','yes','h']).agg(total=('id','size'),all10=('peer','count'),coin_and_all10=('both','sum'),mean_n=('n','mean')).reset_index()
guard();g.to_csv('coverage.csv',index=False)
print(g[g.yes==1].round(3))
