"""Fixed rule for statistical peers. No trade outcomes used."""
from datetime import datetime
from zoneinfo import ZoneInfo
import sys
import numpy as np
import pandas as pd

def guard():
    if datetime.now(ZoneInfo("Europe/Vienna")).year >= 2027:raise SystemExit(2)
def read(p,**kw):
    guard()
    return pd.read_csv(p,**kw)
def save(x,p):
    guard()
    x.to_csv(p,index=False)

guard()
sys.path.insert(0,'../v44/src')
from select30 import EXCLUDED
events=read('../audited25/events.csv',parse_dates=['day'])
assert events.id.is_unique and events.day.between("2021-12-01","2026-11-24").all()
prior=read('../market26/days.csv',parse_dates=['day']).set_index('day')
d=pd.concat([read(f'../v44/src/days{i}.csv',names=['c','day','open','close','volume']) for i in range(8)])
d=d[(d.day!='missing')&d.c.str.endswith('USDT')].drop_duplicates()
d.day=pd.to_datetime(d.day)
assert d.day.max() <= pd.Timestamp("2026-11-30")
d=d.set_index(['day','c']).astype(float)
x=d.open.unstack().reindex(pd.date_range("2021-09-01","2026-11-30"))
v=d.volume.unstack().reindex_like(x)
r=x.where(x>0).pct_change(fill_method=None)
universe=v.where(v>0).rolling(7).sum().shift(2).drop(columns=[c for c in x if c[:-4] in EXCLUDED])
cols=universe.columns
assert cols.is_monotonic_increasing
univ=universe.notna() & r[cols].shift().notna()
assert univ.loc[prior.index].sum(axis=1).eq(prior.supply).all()
def corr(a,b):
    # Candidate rows and peer rows have shape n x 60. All operations are pairwise-complete.
    u=np.isfinite(a).astype(float);w=np.isfinite(b).astype(float)
    a=np.nan_to_num(a);b=np.nan_to_num(b)
    n=u@w.T
    i=a@w.T;j=u@b.T
    l=(a*a)@w.T*n-i*i;m=u@(b*b).T*n-j*j
    p=a@b.T*n-i*j
    z=np.full_like(n,np.nan)
    np.divide(p,np.sqrt(np.maximum(l*m,0)),out=z,where=(n>=30)&(l>1e-14)&(m>1e-14))
    return z
rows=[]
for D,g in events.groupby('day'):
    guard()
    di=x.index.get_loc(D)
    peers=cols[univ.loc[D].values]
    assert set(g.coin)<=set(peers)
    z=r.iloc[di-63:di-3][peers]
    assert len(z)==60 and z.index[-1]==D-pd.Timedelta('4d')
    cor=corr(z[g.coin].values.T,z.values.T)
    for k,i in enumerate(g.itertuples()):
        row=cor[k]
        row[peers.get_loc(i.coin)]=np.nan
        ids=np.flatnonzero(row>0)
        sel=ids[np.argsort(-row[ids],kind='stable')[:10]]
        values=[]
        if len(sel)==10:
            values=list(peers[sel])
            if k==0:
                a=z[values].corrwith(z[i.coin])
                np.testing.assert_allclose(a.values,row[sel],atol=1e-9)
        rows.append((i.id,D,i.coin,len(ids),row[sel[-1]] if len(sel) else np.nan,*values))
pcols=[f'p{i}' for i in range(10)]
audit=pd.DataFrame(rows,columns=['id','day','coin','n','rmin',*pcols])
assert len(audit)==15278 and set(audit.id)==set(events.id)
save(audit,'audit.csv')
print('pairs',len(audit),audit.n.min(),sum(audit.n>=10),flush=True)
