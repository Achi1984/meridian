"""Count ambiguity if the D open is not known at decision time. No alternative PnL tests."""
from prepare import *
import sys
guard()
sys.path.insert(0,'../v44/src')
from select30 import EXCLUDED
d=pd.concat([read('../v44/src/days%d.csv'%i,names=['c','day','o','z','v']) for i in range(8)])
d=d[(d.day!='missing')&d.c.str.endswith('USDT')].drop_duplicates()
d.day=pd.to_datetime(d.day)
d=d.set_index(['day','c']).astype(float)
guard()
x=pd.read_pickle('../v44/x')
v=d.v.unstack().reindex_like(x)
r=v.where(v>0).rolling(7).sum().shift(2).drop(columns=[c for c in x if c[:-4] in EXCLUDED])
rank=r.loc['2021-12-01':'2026-11-24'].rank(axis=1,ascending=False,method='first')
loss=x.shift(1)/x.shift(31)-1
vol=x.pct_change(fill_method=None).shift().rolling(14).std()
a=rank.where((rank<=200)&(loss<=-.2)&vol.notna()).stack().rename('rk').reset_index()
a.columns=['day','c','rk'];a=a[~a.day.between('2023-12-26','2023-12-31')]
last={};keep=[];amb=[]
for t in a.itertuples():
    if (t.day-last.get(t.c,pd.Timestamp('2000-01-01'))).days>=6:
        if t.rk>30:amb.append((t.day,t.c))
        if pd.notna(x.at[t.day,t.c]):
            last[t.c]=t.day
            if t.rk>30:keep.append((t.day,t.c))
ref=read('../v44/events.csv',usecols=['day','c'],parse_dates=['day'])
assert set(keep)==set(zip(ref.day,ref.c)) and len(keep)==16568
raw=pd.DataFrame(amb,columns=['day','c']).groupby('day').size()
f=read('panel.csv',parse_dates=['day'])
f['extra']=f.day.map(raw)-f.N
assert f.extra.min()>=0
print(len(amb),len(keep),int(f.extra.sum()),(f.extra>0).sum(),((f.N<=3)&(f.N+f.extra>3)).sum())
print(f[f.extra>0][['day','N','extra']].head())
