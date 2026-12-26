from source import *
import zipfile,io,hashlib,concurrent.futures as cf
base=pd.Timestamp('2021-11-01')
t0=int(base.timestamp()/3600)
cols=allow.columns
s=pd.Index(sorted(set(cols)|{'BTCUSDT','ETHUSDT'}))
obs=read('todo.csv')
audit=read('../h18/audit.csv')
a=obs.merge(audit,left_on=['c','month'],right_on=['coin','month'],validate='1:1')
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
guard();print(len(obs),len(a),flush=True)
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
def ret_at(off):
 if off%24==0:return r[cols].shift(off//24).loc[days].values
 def val(k):return hmat[codes[None,:],targets[:,None]-k]
 return val(off)/val(off+24)-1
for h in (1,4,12):
 measure(h,[ret_at(k*h) for k in range(3)])
print(tab[['supply','n1','n4','n12','n24','n72']].describe())
for h in (1,4,12,24,72):
 f=tab['n'+str(h)]/tab.supply
 print(h,f.min(),f.median(),(f==1).sum(),tab['n'+str(h)].sum(),tab.supply.sum())
guard();tab.to_csv('days.csv')
