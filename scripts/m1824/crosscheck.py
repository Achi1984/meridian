from study import *
import reference
def check():
 e,l=load()
 x=l.merge(read('delay.csv'),on=['id','lag'],validate='m:1')
 guard();z=np.memmap('../v44/series',mode='r',dtype='<f8',shape=(16568,2,7201))
 guard();orig=pd.read_pickle('../v44/data')
 x=x.merge(orig[orig.h==120][['id','fee']],on='id',validate='m:1')
 ix=x.id.values;j=np.minimum(x.t,x.j).values
 exitprice=(x.fill+np.where(x.j<x.t,z[ix,0,j]/x.price,x.fill))*.5
 fr=(.5*(z[ix,1,j]+z[ix,1,x.t.values])-x.f0)/x.price
 out=[reference.short(*a) for a in zip(x.amt,exitprice,fr,x.c*x.fee)]
 np.testing.assert_allclose(out,x.pnl,rtol=0,atol=1e-9)
 r=read('results.csv')
 for v in r.itertuples():
  q=segment(l[(l.b==v.b)&(l.c==v.c)&(l.lag==v.lag)&(l.rule==v.rule)],v.seg)
  np.testing.assert_allclose(reference.stress(q.pnl.tolist(),q.week.dt.strftime('%Y-%m-%d').tolist()),[v.net,v.no5,v.no10,v.both],rtol=0,atol=1e-9)
 t=read('tests.csv')
 np.testing.assert_allclose(reference.holm(t.p.tolist()),t.holm,rtol=0,atol=1e-10)
 print('checked',len(x),len(r),len(t))
if __name__=='__main__':check()
