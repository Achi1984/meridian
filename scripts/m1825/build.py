from datetime import datetime
from zoneinfo import ZoneInfo
from pathlib import Path
import pandas as pd,numpy as np,sys,shutil
def check():
 if datetime.now(ZoneInfo('Europe/Vienna')).year>=2027:raise SystemExit(2)
def read(s,**kw):
 check();return pd.read_csv(s,float_precision='round_trip',**kw)
def src(s):
 check();return Path('../m1824/'+s).read_text()
def save(f,s):
 check();Path(f).write_text(s)
def generate(n):
 for file in ('random.cpp','delayed.cpp'):
  save(file,src(file).replace('../v44/series','series').replace('../v44/meta','metadata').replace('15127',str(n)))
 save('flags.py',src('flags.py').split('def events')[0]+"""def events():
 return read('events.csv')
""")
 for f in ('randomstats.py','inference.py'):save(f,src(f))
 a=src('study.py');save('study.py',a[:a.index(' base=read')]+a[a.index(' return e,x'):])
 a=src('quality.py').replace('../v44/series','series')
 save('quality.py',a[:a.index(" b['included']")]+a[a.index(" x=l.merge"):a.index(' guard();orig=')]+""" x=x.merge(read('rates.csv'),on='id',validate='m:1')
"""+a[a.index(' ix=x.id'):].replace('../v44/series','series'))
save('short.py',src('delay.py').split('def run(')[0])
from short import short
def expand():
 a=read('../v44/beta.csv',parse_dates=['day']).rename_axis('id')
 check();x=pd.read_pickle('../v44/x').pct_change(fill_method=None)
 q=read('../b25/eligibility.csv',index_col='id')
 ids=set(read('../v44/events18.csv').id)
 check();data=np.load('../d25/final_paths.npz')
 check();z={k:data[k] for k in ('id','a','f','end','fee')}
 assert len(set(z['id']))==len(z['id']) and not ids.intersection(z['id'])
 check();shutil.copyfile('../v44/series','series')
 check();s=np.memmap('series',dtype='<f8',mode='r+',shape=(16568,2,7201))
 orig=read('../m1824/delay.csv')
 check();meta={int(i.split()[0]):i.split() for i in Path('../v44/meta').read_text().splitlines()}
 assert ids==set(meta)
 rows=[]
 for i,arr,f,end,fee in zip(z['id'],z['a'],z['f'],z['end'],z['fee']):
  check(); assert q.at[i,'beta_why']=='ok'
  if end<=15:continue
  arr=arr[:end+1];f=f[:end+1]
  assert (arr>0).all() and np.isfinite(arr).all() and np.isfinite(f).all() and np.isfinite(fee)
  assert arr[0,0]==1 and f[0]==0
  s[i,0,:end+1]=arr[:,0];s[i,1,:end+1]=f
  for lag in (0,1,5,15):
   p=arr[lag,0];f0=f[lag]
   t,j,fill=short(arr[lag:]/p,a.at[i,'stop']);t+=lag
   if j<7201:j+=lag
   ex=fill if j>=t else (fill+arr[j,0]/p)/2
   fund=((f[t]+f[min(t,j)])/2-f0)/p
   rows.append([i,lag,t,j,fill,p,f0,*[1-ex+fund-c*fee*(1+ex) for c in (1,2,3)]])
   if not lag:
    meta[i]=[i,0,0,fee,a.at[i,'stop'],a.at[i,'rk'],a.at[i,'block'],a.at[i,'marketflag'],0,0,0,t,j,fill]
 check();s.flush()
 h=pd.concat([orig,pd.DataFrame(rows,columns=orig.columns)],ignore_index=True)
 a=a.loc[sorted(meta)]
 assert set(a.index)==set(h.id) and len(h)==4*len(a)
 a['nc']=pd.factorize(a.c,sort=True)[0]
 check()
 with open('metadata','w') as fout:
  D=lambda n:pd.Timedelta(days=n)
  for day,g in a.groupby('day'):
   prev=a[(a.day<day)&(a.day>day-D(5))]
   pool=pd.concat([prev.c,g.c])
   corr=x.loc[day-D(30):day-D(1),pool.unique()].corr(min_periods=30).fillna(1).abs()
   for i,r in g.iterrows():
    blocked=[j for j,v in pool.items() if corr.at[r.c,v]>=.70]
    m=meta[i];m[1]=(day-pd.Timestamp('2021-12-01')).days;m[2]=r.nc
    if i in ids:assert set(blocked)&ids==set(map(int,m[15:]))
    print(*m[:14],len(blocked),*blocked,file=fout)
 e=a[['c','day','phase','band','block','gone','gap']].rename(columns={'c':'coin','block':'b'}).join(q[['yes','path','near5']]).reset_index()
 assert e.groupby('day').yes.nunique().max()==1
 check();e.to_csv('events.csv',index=False)
 check();e[['id','phase','band','yes']].to_csv('flags',sep=' ',index=False,header=False)
 check();h.to_csv('delay.csv',index=False)
 check();h.merge(e[['id','yes']],on='id')['id lag t j fill price f0 yes'.split()].to_csv('delayflags',header=False,index=False,sep=' ')
 check();pd.DataFrame([(i,m[3]) for i,m in meta.items()],columns=['id','fee']).to_csv('rates.csv',index=False)
 generate(len(e))
 print(e.groupby(['path','near5']).yes.agg(['size','sum']))
if __name__=='__main__':expand()
