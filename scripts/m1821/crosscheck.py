"""PYTHONPATH=../m1821_reference python crosscheck.py with Claude #2556."""
from stat21 import read,np,guard
import reference
guard()
t=read('tests.csv')
np.testing.assert_allclose(reference.holm(t.p.tolist()),t.holm,atol=1e-12)
x=read('tape.csv').merge(read('../v44/events18.csv')[['id','day','S','S2','L','L2','phase']],on='id',validate='m:1')
q=read('attribution.csv').set_index(['b','s','c','mode','phase'])
n=0;count=0
for key,y in x[x['mode']!='R'].groupby(['b','s','c','mode','phase']):
 ret=('S' if key[1]<0 else 'L')+('2' if key[2]==2 else '')
 vals=np.zeros(4)
 for day,g in y.groupby('day'):
  mask=g.taken.to_numpy()>0
  r=g[ret].to_numpy()
  z=reference.decompose(r.tolist(),r[mask].tolist(),g.amt.to_numpy()[mask].tolist(),g.pnl.to_numpy()[mask].tolist())
  eq=(g.even.to_numpy()*r).sum()
  assert abs(eq-z[0]-z[1])<1e-9 and abs(z[0]-r.mean()*g.amt.to_numpy().sum())<1e-9
  vals+=z;n+=1;count+=mask.sum()
 np.testing.assert_allclose(vals,q.loc[key,['quality','selection','size_effect','exit_effect']].to_numpy(),atol=1e-7)
print('Claude',n,'day-cells',count,'fills and 160 Holm values')
