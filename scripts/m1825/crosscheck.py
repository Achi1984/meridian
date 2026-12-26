from study import *
import reference
def check():
 e,l=load()
 x=l.merge(read('delay.csv'),on=['id','lag'],validate='m:1')
 guard();z=np.memmap('series',mode='r',dtype='<f8',shape=(16568,2,7201))
 x=x.merge(read('rates.csv'),on='id',validate='m:1')
 ix=x.id.values;j=np.minimum(x.t,x.j).values
 exitprice=(x.fill+np.where(x.j<x.t,z[ix,0,j]/x.price,x.fill))*.5
 fr=(.5*(z[ix,1,j]+z[ix,1,x.t.values])-x.f0)/x.price
 out=[reference.netto(*a) for a in zip(x.amt,exitprice,fr,x.c*x.fee)]
 np.testing.assert_allclose(out,x.pnl,rtol=0,atol=1e-9)
 print('net',len(x))
 guard();q=np.load('../d25/final_paths.npz')
 d=read('delay.csv').set_index(['id','lag'])
 b=read('../v44/beta.csv')
 n=0
 for i,a,end in zip(q['id'],q['a'],q['end']):
  for lag in (0,1,5,15):
   guard()
   t,j,f=reference.short((a[lag:end+1]/a[lag,0]).tolist(),b.at[i,'stop'])
   z=d.loc[i,lag]
   assert (t+lag,j+lag if j<7201 else j)==(z.t,z.j) and abs(f-z.fill)<1e-10,(i,lag,t,j,f,z)
   n+=1
 print('paths',n)
check()
