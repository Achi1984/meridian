"""Reproduce the sample boundary using time-stamped historical inputs."""
from datetime import datetime
from zoneinfo import ZoneInfo
from pathlib import Path
import numpy as np
import pandas as pd
def check():
    if datetime.now(ZoneInfo('Europe/Vienna')).year>=2027:raise SystemExit('closed')
def read(path,**kw):
    check();return pd.read_csv(path,**kw)
def write(q,p):
    check();q.to_csv(p,index=False)
V=Path('../v44')
b=read(V/'beta.csv',parse_dates=['day','last']).rename_axis('id').reset_index()
assert len(b)==16568 and b.day.max()<=pd.Timestamp('2026-11-24')
check();x=pd.read_pickle(V/'x')
assert x.index.equals(pd.date_range('2021-09-01','2026-11-30'))
t=x.index.get_indexer(b.day)
j=x.columns.get_indexer(b.c)
assert min(j)>=0 and min(t)>=61
val=x.to_numpy()
def mov(c):
    y=x[c].to_numpy()
    return (y[t-1]/y[t-2]-1)-(y[t-2]/y[t-3]-1)
b['lead']=mov('ETHUSDT')-mov('BTCUSDT')
assert np.isfinite(b.lead).all()
b['yes']=(b.lead>0).astype(int)
r=read('../m1823/context.csv',usecols=['id','lead'])
np.testing.assert_allclose(b.lead.iloc[r.id],r.lead,rtol=0,atol=1e-14)
assert np.array_equal(b.yes.iloc[r.id],r.lead>0)
b['kept']=b.id.isin(r.id)
err=read(V/'f.err')
b['path']=b.id.map(err.set_index('id').why.str.split().str[0]).fillna('unresolved')
b.loc[b.kept,'path']='ok'
b.loc[b.marketflag<0,'path']='beta'
b['near5']=(b['last']-b.day).dt.days<5
Y=val[t[:,None]-np.arange(61,30,-1),j[:,None]]
b['n31']=np.isfinite(Y).sum(axis=1)
b['ageD']=t-np.isfinite(val).argmax(axis=0)[j]
P=np.diff(np.log(Y),axis=1)
b['n30']=np.isfinite(P).sum(axis=1)
X=np.diff(np.log(x[['BTCUSDT','ETHUSDT']].values),axis=0)[t[:,None]-np.arange(61,31,-1)]
assert np.isfinite(X).all()
X-=X.mean(axis=1,keepdims=True)
P-=P.mean(axis=1,keepdims=True)
ok=np.isfinite(P).all(1)&((P*P).sum(1)>=1e-14)&(np.linalg.matrix_rank(X)==2)
assert (ok==(b.marketflag>=0)).all()
coef=np.linalg.pinv(X[ok])@P[ok,:,None]
np.testing.assert_allclose(coef[:,:,0],b.loc[ok,['b1','b2']],atol=1e-12)
b['beta_why']=np.select([ok,b.ageD<61,b.n31<31],['ok','short','gap'],'degenerate')
cols='id c day block band phase lead yes beta_why ageD n31 n30 path near5'.split()
write(b[cols],'eligibility.csv')
print(b.groupby(['block','beta_why']).yes.agg(['size','sum']))
print(b.groupby(['path','near5']).yes.agg(['size','sum']))
print(b[b.path=='beta'].groupby(['block','band']).yes.agg(['size','sum']))
print(b[b.path=='beta'].c.nunique(),b[b.path=='beta'].day.nunique())
print(b[b.path=='beta'].groupby(['beta_why']).ageD.agg(['min','max']))
check();bad=pd.read_pickle(V/'bad')
print('bad',len(bad),b.loc[list(bad),['id','c','day','near5','path']].to_string(index=False))
assert set(bad).issubset(set(b.id[b.path=='unresolved']))
b.loc[list(bad),'path']=np.where(b.loc[list(bad),'near5'],'audit_near5','audit_flat')
write(b.loc[~b.kept,cols],'excluded25.csv')
# Count invalid calendar dates in the 30-return beta frame, independent of future data.
g=(b.beta_why=='gap').values
miss=pd.DataFrame({'id':b.id[g].repeat(31),'missing':x.index[(t[g,None]-np.arange(61,30,-1)).ravel()],'absent':~np.isfinite(Y[g].ravel())})
gaps=miss[miss.absent].merge(b[['id','c']],on='id').groupby('missing').agg(events=('id','size'),symbols=('c','nunique')).reset_index()
write(gaps,'beta_dates.csv')
print(gaps.nlargest(10,'events'))
print(miss[miss.absent].merge(b[['id','c']],on='id').groupby(['missing']).c.unique().head(5))
print(miss[miss.absent].merge(b[['id','c']],on='id').groupby('c').size().head())
import io,zipfile,subprocess,re,hashlib,concurrent.futures as cf
req=miss[miss.absent].merge(b[['id','c']],on='id').query("missing<'2023-01-01'").copy()
def original(q):
    c,d=q
    assert re.fullmatch('[A-Z0-9]+USDT',c) and d.year==2022
    z=f'https://data.binance.vision/data/futures/um/daily/klines/{c}/1m/{c}-1m-{d.date()}.zip'
    check();p=subprocess.run(['curl','-fsL','--max-time','7',z],capture_output=True)
    if p.returncode:return [c,d,None,None]
    check();a=zipfile.ZipFile(io.BytesIO(p.stdout))
    check();lines=a.read(a.namelist()[0]).decode().splitlines()
    rows=[row.split(',') for row in lines if row.split(',')[0].isdigit()]
    if len(rows)!=1440 or any(int(r[0])!=d.value//1000000+60000*i for i,r in enumerate(rows)) or sum(float(r[7]) for r in rows)<=0:return [c,d,None,None]
    return [c,d,float(rows[0][1]),hashlib.sha256(p.stdout).hexdigest()]
import sys
if '--refresh' in sys.argv:
    with cf.ThreadPoolExecutor(12) as pool:
        results=list(pool.map(original,list(req[['c','missing']].drop_duplicates().itertuples(index=False,name=None))))
    z=pd.DataFrame(results,columns=['c','missing','open','sha256'])
    write(z,'daily25.csv')
else:
    check()
    if not Path('daily25.csv').exists():raise SystemExit(0)
    z=read('daily25.csv',parse_dates=['missing'])
rec=req.merge(z,on=['c','missing']).groupby('id').open.count()+b.n31
print('recovered',len(z),z.open.count(),(rec==31).sum())
print('recovered',b[~ok&(rec==31)].yes.agg(['size','sum']))
