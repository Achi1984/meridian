from analysis26 import *
def holm(p):
 order=np.argsort(p)
 out=np.zeros(len(order));out[order]=np.minimum(1,np.maximum.accumulate(np.asarray(p)[order]*np.arange(len(order),0,-1)))
 return out
def weight(n,k,seed):
 check();rng=np.random.default_rng(seed)
 for j in range(50):
  check();u=rng.integers(n,size=(2000,(n+k-1)//k))
  ix=((u[:,:,None]+np.arange(k))%n).reshape(2000,-1)[:,:n]
  out=np.zeros((2000,n));np.add.at(out,(np.arange(2000)[:,None],ix),1)
  yield out
def calc(q,b,f):
 n=len(q);k=4 if f=='week' else 2
 v=q[features].values
 mat=np.column_stack([q.net.values,v,np.where(q.sign.values[:,None]>0,v,np.nan),np.where(q.sign.values[:,None]<0,v,np.nan)])
 mask=np.isfinite(mat).astype(float);z=np.nan_to_num(mat)
 def avg(w):
  d=w@mask
  return np.divide(w@z,d,where=d>0,out=np.full_like(d,np.nan))
 return np.vstack([np.sum(mask,axis=0),avg(np.ones(n)),*map(avg,weight(n,k,182600+10*b+k))])
def test(id,f,x,y):
 nx,ny=int(x[0]),int(y[0]);obs=x[1]-y[1];s=x[2:]-y[2:]
 p=1.;lo=hi=np.nan
 if min(nx,ny)>=10 and np.isfinite(s).all() and np.ptp(s)>1e-14:
  lo,hi=np.percentile(s,[2.5,97.5])
  p=(1+np.sum(abs(s-obs)>=abs(obs)-1e-12))/(len(s)+1)
 return [id,f,nx,ny,x[1],y[1],obs,lo,hi,p]
def main():
 a=read('periods.csv')
 mat={(b,f):calc(q,b,f) for (b,f),q in a.groupby(['b','freq'])}
 rows=[test('late_early',name,mat[1,'week'][:,j],mat[0,'week'][:,j]) for j,name in enumerate(['net']+features)]
 for (b,f),m in mat.items():
  for j,name in enumerate(features):rows.append(test(f'{b}_{f}',name,m[:,13+j],m[:,25+j]))
 t=pd.DataFrame(rows,columns='contrast feature n1 n0 mean1 mean0 diff lo hi p'.split())
 old=base('tests')
 assert len(t)==61 and len(old)==336
 t['holm61']=holm(t.p)
 both=holm(np.r_[t.p,old.p])
 t['holm397']=both[:61];old['holm397']=both[61:]
 save(t,'contrasts');save(old,'legacy')
 print(t.query("contrast=='late_early'").round(6).to_string(index=False))
 print(t.query("contrast!='late_early'").nsmallest(4,'p').round(5).to_string(index=False))
 print('significant',sum(t.holm61<.05),sum(t.holm397<.05),sum(old.holm397<.05))
if __name__=='__main__':main()
