"""Time-lagged USD-M market panel. Reuse historical masks from M18.28."""
from datetime import datetime
from zoneinfo import ZoneInfo
import sys
if datetime.now(ZoneInfo('Europe/Vienna')).year>=2027:raise SystemExit(2)
sys.path.insert(0,'../breadth28')
from source import *
days=pd.DatetimeIndex(e.day.drop_duplicates().sort_values())
allow=ret.loc[days].notna()
tab=pd.DataFrame(index=days)
tab['supply']=allow.sum(axis=1)
def byday(off):
 assert off%24==0
 return x.shift(1+off//24).loc[days]
def save_ret(h,df):
 guard();df[allow.columns].where(allow).to_pickle(f'ret{h}.pkl')
for h in (24,72):
 save_ret(h,byday(0)/byday(h)-1)
print('daily saved',flush=True)
import zipfile,io,hashlib,concurrent.futures as cf
base=pd.Timestamp('2021-11-01')
t0=int(base.timestamp()/3600)
cols=allow.columns
s=pd.Index(sorted(set(cols)|{'BTCUSDT','ETHUSDT'}))
audit=read('../h18/audit.csv')
a=audit[audit.coin.isin(s)].rename(columns={"coin":"c"})
def unpack(item):
 c,m,sha=item
 guard()
 assert '2021-11'<=m<='2026-11'
 z=Path(f'../h18/store/{c}-1h-{m}.zip').read_bytes()
 assert hashlib.sha256(z).hexdigest()==sha
 guard()
 with zipfile.ZipFile(io.BytesIO(z)) as archive:
  lines=archive.read(archive.namelist()[0]).splitlines()
  if not lines[0].split(b',')[0].isdigit():lines=lines[1:]
  p=np.array([i.split(b',',2)[:2] for i in lines],dtype=float)
  ix=(p[:,0]//3600000).astype(int)-t0
  assert ix.min()>=0 and ix.max()<24*len(pd.date_range(base,'2026-11-30'))
  return c,ix,p[:,1]
guard();print(len(a),flush=True)
with cf.ProcessPoolExecutor(4) as pool:
 work=pool.map(unpack,a[['c','month','sha256']].itertuples(index=False,name=None),chunksize=40)
 hmat=np.full((len(s),len(pd.date_range(base,'2026-11-30'))*24),np.nan)
 for c,ix,price in work:hmat[s.get_loc(c),ix]=price
print('hourly done',flush=True)
m=read('../h18/mindex.csv')
guard()
with np.load('../h18/minute.npz') as z:
 ix=z['ts'];p=z['px']
i=np.repeat(s.get_indexer(m.coin),m.bars.values)
assert min(i)>=0
orig=hmat[i,ix]
miss=~np.isfinite(orig)
conflict=~miss & ~np.isclose(orig,p,atol=0,rtol=1e-8)
hmat[i[miss],ix[miss]]=p[miss]
hmat[i[conflict],ix[conflict]]=np.nan
print('minute supplementary',miss.sum(),'conflict',conflict.sum(),flush=True)
del orig,miss,conflict,i,ix,p
targets=((days-base).days.to_numpy()-1)*24
codes=s.get_indexer(cols)
def px(off):
 if off%24==0:return byday(off)[s]
 return pd.DataFrame(hmat[:,targets-off].T,index=days,columns=s)
panels=[]
for h in (1,4,12,24,72):
 vals=[px(i*h) for i in range(3)]
 r1=vals[0]/vals[1]-1
 r2=vals[1]/vals[2]-1
 save_ret(h,r1)
 r1=r1.copy()
 r2=r2.copy()
 mkt=r1[cols].where(allow)
 rs=[(vals[i][cols]/px(i*h+24)[cols]-1).values for i in range(3)]
 mask=allow.to_numpy().copy()
 for a in rs:mask &= np.isfinite(a)
 n=mask.sum(axis=1)
 b0,b1,b2=[((a>0)&mask).sum(axis=1)/np.where(n>0,n,np.nan) for a in rs]
 panel=pd.DataFrame(dict(h=h,btc=r1.BTCUSDT,eth=r1.ETHUSDT,market=mkt.mean(axis=1),breadth=b0,prior=b1,accel=(b0-2*b1+b2)/h**2,n_breadth=n,n_market=mkt.count(axis=1),supply=tab.supply),index=days)
 q=e[['id','coin','day']].join(panel,on='day')
 i=days.get_indexer(e.day);j=s.get_indexer(e.coin)
 q['coinret']=r1.to_numpy()[i,j]
 q['prev']=r2.to_numpy()[i,j]
 panels.append(q)
 print('h',h,q[['coinret','prev','btc','eth']].count().to_dict(),flush=True)
guard()
out=pd.concat(panels)
out['speed']=(out.breadth-out.prior)/out.h
out.sort_values(['id','h'])['id h coinret prev btc eth market breadth prior accel'.split()].to_csv('data.csv',index=False)
guard();out.drop_duplicates(['day','h'])['day h n_market n_breadth supply'.split()].to_csv('coverage.csv',index=False)
