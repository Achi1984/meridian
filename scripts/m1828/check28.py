from study28 import *
import reference as ref
a=read('signals.csv')
for v in a.itertuples():
 y=ref.flags(v.altret,v.breadth,round(v.prior,14),v.volume,v.rotation,v.peerweak)
 assert list(y)==[bool(getattr(v,k)) for k in names[:6]],(v.id,y)
 for key,side in [('short',-1),('long',1)]:
  assert abs(float(ref.risk_return(getattr(v,key+'_net'),v.stop,v.fee,side))-getattr(v,key))<1e-10
t=read('inference.csv')
old=pd.concat([read('../m1827/'+k+'.csv')[['p']] for k in ['legacy','tests']])
sup=read('dominance.csv')
for p,key in [(t.p.tolist(),'holm124'),(t.p.tolist()+old.p.tolist(),'holm594'),(t.p.tolist()+old.p.tolist()+sup.p.tolist(),'holm603')]:
 np.testing.assert_allclose(np.asarray(ref.holm(p),dtype=float)[:len(t)],t[key],atol=1e-10)
print(len(a),len(t))
