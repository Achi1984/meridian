from datetime import datetime
from zoneinfo import ZoneInfo
from pathlib import Path
import numpy as np,pandas as pd,os,sys
def guard():
 if datetime.now(ZoneInfo('Europe/Vienna')).year>=2027:raise SystemExit(2)
def src(f):
 guard();return Path('../audited25/'+f).read_text()
def save(f,s):
 guard();Path(f).write_text(s)
def read(f):
 guard();return pd.read_csv('../audited25/'+f,float_precision='round_trip')
def dyn(a,d):
 p=a[:,0]
 hit=np.where(a[:-1,2]-1<=-d+1e-13)[0]
 t=hit[0]+1 if len(hit) else len(a)-1
 fill=min(1-d,p[t-1],p[t]) if len(hit) else p[t]
 take=np.where(a[:t,3]-1>=d)[0];j=7201
 if len(take) and take[0]+2<t:
  j=take[0]+2
  best=np.maximum.accumulate(np.r_[p[j],a[j:t-1,1]])
  levels=np.maximum(1,best-d)
  ix=np.where(a[j:t,2]<=levels)[0]
  if len(ix):
   k=ix[0];t=j+k+1;fill=min(levels[k],p[t-1],p[t])
 return int(t),int(j),float(fill)
def prepare(quick=False):
 guard();s=np.memmap('../audited25/series',mode='r',dtype='<f8',shape=(16568,2,7201))
 guard();z=np.load('../d25/final_paths.npz')
 guard();special={i:a[:t+1] for i,a,t in zip(z['id'],z['a'],z['end'])}
 m={int(row.split()[0]):row.split() for row in src('metadata').splitlines()}
 e=read('events.csv')
 if not quick:
  guard();here=os.getcwd();os.chdir('../v44');sys.path.insert(0,os.getcwd());import engine
  def offline(*args):raise FileNotFoundError('offline')
  engine.patch=engine.api=engine.fetch=offline
 rows=[]
 for r in e.sort_values(['coin','day']).itertuples():
  guard();i=r.id;q=m[i];fee,d=map(float,q[3:5]);price,f=s[i]
  if i in special:
   a=special[i];q[8:11]=list(map(str,dyn(a,d)))
  elif not quick:
   guard();_,a,fx,_=engine.window(r.coin,pd.Timestamp(r.day))
   assert np.array_equal(fx,f)
  if not quick:assert np.array_equal(a[:,0],price[:len(a)])
  for lag in ((0,) if quick else (0,1,5,15)):
   p,f0=price[lag],f[lag]
   if quick:t,j,fill=int(q[8]),int(q[9]),float(q[10])
   else:
    t,j,fill=dyn(a[lag:]/p,d);t+=lag
    if j<7201:j+=lag
    if lag==0:assert (t,j,fill)==(int(q[8]),int(q[9]),float(q[10]))
   assert lag<t<=7200 and (j==7201 or lag<j<t)
   ex=fill if j>=t else (fill+price[j]/p)/2
   fund=((f[t]+f[min(t,j)])/2-f0)/p
   rows.append([i,lag,t,j,fill,p,f0,*[ex-1-fund-c*fee*(1+ex) for c in (1,2,3)]])
 if not quick:os.chdir(here)
 x=pd.DataFrame(rows,columns='id lag t j fill price f0 ret ret2 ret3'.split()).sort_values(['id','lag'])
 assert np.isfinite(x.values).all()
 if quick:
  save('metadata',''.join(' '.join(r)+'\n' for r in m.values()))
  save('random.cpp',src('random.cpp').replace('for(int s:{-1})','for(int s:{1})').replace('string("AZRF")','string("ZF")'))
 guard();x.to_csv('delay.csv',index=False)
 guard();x.merge(e[['id','yes']],on='id')['id lag t j fill price f0 yes'.split()].to_csv('delayflags',header=False,index=False,sep=' ')
 code=src('delayed.cpp').replace('a[id].x[1]','a[id].x[0]').replace('sim(b,-1,-1,','sim(b,-1,1,')
 save('delayed.cpp',code.replace('for(int h:{0,1,5,15})','for(int h:{0})') if quick else code)
 print(len(rows))
if __name__=='__main__':prepare('--quick' in sys.argv)
