from study27 import *
import reference as ref
s=prices();q=read('paths.csv')
for r in q.itertuples():
 check();p=s[r.id,0,:r.t+1].tolist();p[-1]=r.fill
 f=s[r.id,1,:r.t+1].tolist()
 z=ref.path(p,f,r.j,r.amt,r.fee)
 np.testing.assert_allclose(z,[r.fall,r.low_h,r.under_h,r.adverse,r.bounce,r.giveback,r.pnl],atol=1e-9,rtol=0)
a=read('tests.csv');b=read('legacy.csv')
np.testing.assert_allclose(ref.holm(a.p.tolist()),a.holm73,atol=1e-10)
np.testing.assert_allclose(ref.holm(a.p.tolist()+b.p.tolist()),np.r_[a.holm470,b.holm470],atol=1e-10)
print(len(q),len(a),len(a)+len(b))
