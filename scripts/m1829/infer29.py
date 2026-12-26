from study29 import *
from infer26 import test,weight,holm
def random_summary():
 w=read('paths.csv')
 assert len(w)==120012
 rows=[]
 for (b,c,mode),g in w[w['mode'].isin(['F','R'])].groupby(['b','c','mode']):
  assert g.run.nunique()==10000
  for k in ['net','no5','no10','both','dd','p1','p2','p3','r0','r1','r2','r3']:
   u=g[k]
   rows.append([b,c,mode,k,u.mean(),*u.quantile([.025,.5,.975]),(u>0).mean()])
 save(pd.DataFrame(rows,columns='b c mode field avg lo median hi positive'.split()),'random')
 e=base('events')
 e['year']=e.day.str[:4]
 tape=read('tape.csv').merge(e,on=['b','id'])
 save(tape.groupby(['b','c','mode','year'])[['taken','pnl']].sum().reset_index(),'random_year')
 return tape
def infer(a,tape,b):
 idx=pd.DatetimeIndex(pd.to_datetime(base('weekly'+str(b)).week))
 ix=pd.date_range(idx.min(),periods=len(idx)*7)
 h=a[(a.b==b)&a.recovery&(a.yes==1)]
 arr={};counts=[]
 for k,z in h.groupby('h'):
  valid=z[z.label!='missing']
  for name in patterns[:4]:
   g=segment(valid,name)
   arr[str(k)+'_'+name]=g.groupby('day').R1.mean().reindex(ix)
  for key in ['score','btc','eth','market','peer']:
   v=z[z[key].notna()]
   w=v.score<0 if key=='score' else v.coinret<v[key]
   d=v[w].groupby('day').R1.mean()-v[~w].groupby('day').R1.mean()
   arr[str(k)+'_vs_'+key]=d.reindex(ix)
 df=pd.DataFrame(arr)
 assert len(arr)==45 and np.array_equal(ix[::7],idx)
 n=df.notna().values.reshape(len(idx),7,-1).sum(axis=1)
 val=df.fillna(0).values.reshape(len(idx),7,-1).sum(axis=1)
 l=read('ledger.csv').query('b==@b and rule==1').merge(a[a.h==24][['id','week']],on='id')
 def acct(m,c=1,lag=0):
  return l[(l.how==m)&(l.c==c)&(l.lag==lag)].groupby('week').pnl.sum().reindex(idx,fill_value=0)
 rand=tape[(tape.b==b)&(tape['mode']=='F')&(tape.c==1)].copy()
 rand['week']=pd.to_datetime(rand.day).dt.to_period('W').dt.start_time
 rr=rand.groupby('week').pnl.sum().reindex(idx,fill_value=0)
 x=acct(2);acc=dict(alpha=x-acct(0),turnover=x-acct(1),random=x-rr)
 for k in (2,3):acc['fee'+str(k)]=acct(2,k)-acct(0,k)
 for k in (1,5,15):acc['lag'+str(k)]=acct(2,1,k)-acct(0,1,k)
 raw=pd.DataFrame(acc)
 active=list(n.sum(axis=0))+list((raw.abs()>1e-10).sum())
 v=np.column_stack([val,raw.values]);d=np.column_stack([n,np.ones(raw.shape)])
 save(pd.DataFrame(np.column_stack([v,d]),index=idx,columns=[p+i for p in ['sum_','n_'] for i in list(arr)+list(acc)]).rename_axis('week').reset_index(),'weeks'+str(b))
 return calc(b)
def calc(b):
 x=read('weeks'+str(b)+'.csv',index_col=0)
 v=x.values[:,:53];d=x.values[:,53:]
 active=list(d[:,:45].sum(axis=0))+list((np.abs(v[:,45:])>1e-10).sum(axis=0))
 def avg(w):
  c=w@d
  return np.divide(w@v,c,out=np.full_like(c,np.nan,dtype=float),where=c>0)
 draws=np.vstack([active,avg(np.ones(len(x))),*map(avg,weight(len(x),4,182900+b))])
 rows=[]
 for j,k in enumerate(x.columns[:53]):
  z=draws[:,j];zero=np.zeros_like(z);zero[0]=z[0]
  r=test(b,k[4:],z,zero)
  rows.append([b,k[4:],int(r[2]),*r[4:5],*r[7:]])
 return rows
def finish(rows):
 t=pd.DataFrame(rows,columns='b key n mean lo hi p'.split())
 old=pd.concat([read('../m1827/'+k+'.csv')[['p']] for k in ['legacy','tests']]+[read('../m1828/'+k+'.csv')[['p']] for k in ['tests','dominance']])
 assert len(t)==106 and len(old)==603
 t['holm106']=holm(t.p);t['holm709']=holm(np.r_[t.p,old.p])[:106]
 if '--check' in sys.argv:np.testing.assert_allclose(t.iloc[:,2:].values,read('tests.csv').iloc[:,2:].values,atol=1e-10)
 else:save(t,'tests')
 print(t.nsmallest(6,'p').round(5).to_string(index=False))
if __name__=='__main__':
 if '--check' in sys.argv:finish(calc(0)+calc(1))
 else:
  a=data29();tape=random_summary()
  finish(infer(a,tape,0)+infer(a,tape,1))
