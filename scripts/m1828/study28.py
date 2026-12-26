import sys
sys.path.insert(0,'../m1826')
from analysis26 import *
from infer26 import holm,weight,test
names='dist accum rotate weak sector recover all'.split()
cols='lead breadth rotation logturn volume funding oi liq btcshare peerweak'.split()+[f'{k}{h}' for h in (1,4,12,24,72) for k in ('speed','accel')]
def prepare(file='days'):
 e=data().query('phase==3').copy()
 z=read('../breadth28/'+file+'.csv',parse_dates=['day'])
 for k in cols[10:]:
  if k not in z:z[k]=np.nan
 z=z[['day','altret','volume','btcshare','b24']+cols[10:]]
 a=e.merge(z,on='day',validate='m:1').merge(read('../sector28/data.csv'),on='id',validate='1:1')
 a=a.merge(read('../sector28/index.csv',parse_dates=['day']),on='day',validate='m:1')
 assert len(a)==8104 and np.allclose(a.b24,a.breadth)
 a['prior']=a.b24-a.speed24*24
 a['year']=a.day.dt.year;a['period']=a.year.clip(lower=2024)
 a['common']=a.day.dt.strftime('%m-%d')<='11-24'
 assert a[['altret','speed24','volume','rotation','breadth']].notna().all().all()
 a['dist']=((a.altret>=0)&(a.speed24<0)&(a.volume>0)).astype(float)
 a['accum']=((a.altret<0)&(a.speed24>0)&(a.volume>0)).astype(float)
 a['rotate']=(a.rotation>0).astype(float)
 a['weak']=((a.altret<0)&(a.breadth<.5)).astype(float)
 a['sector']=np.where(a.peerweak.isna(),np.nan,((a.peerweak>=.8)&(a.breadth>=.5)).astype(float))
 a['recover']=((a.breadth>=.5)&(a.prior<.5-1e-12)).astype(float)
 a['all']=1.
 a=a.merge(read('../v44/beta.csv').rename_axis('id').reset_index()[['id','stop']],on='id',validate='1:1').merge(base('rates'),on='id',validate='1:1')
 return a
def account(a,folder='audited25'):
 return read('../'+folder+'/ledger.csv').merge(a,on=['b','id'],validate='m:1')
def signals(a,lag=0,c=1):
 t=a[a.yes==1].copy()
 for name,folder,s in [('short','audited25',-1),('long','long28',1)]:
  h=read('../'+folder+'/delay.csv')
  ret='ret'+('' if c==1 else str(c))
  t=t.merge(h[h.lag==lag][['id',ret]].rename(columns={ret:name+'_net'}),on='id',validate='1:1')
  t[name]=t[name+'_net']/(t.stop+t.fee*c*(2-s*t.stop))
 assert len(t)==sum(a.yes)
 return t
def dates(y):
 return pd.date_range(*{2024:('2021-11-29','2024-12-30'),2025:('2024-12-30','2025-12-29'),2026:('2025-12-29','2026-11-23'),0:('2024-12-30','2026-11-23')}[y],freq='W-MON')
def boot(q,yr,seed):
 idx=dates(yr)
 assert q.index.isin(idx).all()
 v=q.groupby(level=0).sum().reindex(idx,fill_value=0).values
 n=q.groupby(level=0).count().reindex(idx,fill_value=0).values
 def calc(w):
  d=w@n
  return np.divide(w@v,d,out=np.full_like(d,np.nan,dtype=float),where=d>0)
 return np.vstack([n.sum(axis=0),calc(np.ones(len(idx))),*map(calc,weight(len(idx),4,seed))])
def paired(q):
 rows=[]
 for y,x in q.groupby('period'):
  arr=[]
  for key in names:
   g=x[x[key]==1].groupby(['week','day'])[['short','long']].mean()
   arr.append(g.rename(columns=lambda k:key+k))
  joint=pd.concat(arr,axis=1).reset_index(level=1,drop=True)
  mat=boot(joint,y,182800+y)
  for j,key in enumerate(names):
   p=[]
   for i,side in enumerate(['short','long']):
    v=mat[:,2*j+i];zero=np.zeros_like(v);zero[0]=v[0]
    r=test(str(y)+'_'+side,key,v,zero);p.append(r);rows.append(r)
   # intersection test against both actions. Intervals for components reported separately
   rows.append([str(y)+'_pause',key,p[0][2],p[1][2],-p[0][4],-p[1][4],-max(p[0][4],p[1][4]),np.nan,np.nan,max(r[-1] if r[4]<0 else 1 for r in p)])
 return rows
def stats(z,t):
 rows=paired(t)
 u=z.set_index('week')
 f=cols+['pnl']
 x=boot(u[u.year==2025][f],2025,18281);y=boot(u[u.year==2026][f],2026,18282)
 rows.extend(test('2025-2026',key,x[:,j],y[:,j]) for j,key in enumerate(f))
 for yr,g in [(2024,u[u.year<=2024]),(0,u[u.year>2024])]:
  v=boot(pd.concat([g[cols].where(g.pnl>0,axis=0),g[cols].where(g.pnl<0,axis=0)],axis=1),yr,18283+yr)
  rows.extend(test('win21_24' if yr else 'win25_26',key,v[:,j],v[:,j+len(cols)]) for j,key in enumerate(cols))
 r=pd.DataFrame(rows,columns='contrast feature n1 n0 mean1 mean0 diff lo hi p'.split())
 old=pd.concat([read('../m1827/'+k+'.csv')[['p']] for k in ['legacy','tests']])
 assert len(r)==124 and len(old)==470
 r['holm124']=holm(r.p);r['holm594']=holm(np.r_[r.p,old.p])[:124]
 save(r,'tests')
 print(r.nsmallest(10,'p').round(5).to_string(index=False))
def main():
 a=prepare();t=signals(a);z=account(a).query('c==1 and lag==0 and rule==1')
 save(z,'entries');save(t[['id','day','period','altret','breadth','prior','volume','rotation','peerweak','stop','fee','long_net','short_net','long','short']+names],'signals')
 stats(z,t)
if __name__=='__main__':main()
