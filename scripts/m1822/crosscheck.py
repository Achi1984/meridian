"""Use unmodified Claude functions from #2560. Expose ambiguous two-coin edge."""
from prepare import *
import reference
guard()
f=read('panel.csv')
t=read('tests.csv')
np.testing.assert_allclose(reference.holm(t.p.tolist()),t.holm,atol=1e-12)
def optional(v):return None if pd.isna(v) else v
mismatch=[]
for i in f.itertuples():
    z=reference.classify(i.N,optional(i.B),optional(i.cluster))
    if z!=i.group:
        assert i.N==2 and i.cluster==.5 and i.paircorr<.7 and i.group=='mixed' and z=='cluster'
        mismatch.append(i.day)
print('direct classifications matched',len(f)-len(mismatch),'exceptions',len(mismatch))
for r in t[t.test=='slope'].itertuples():
    g=f[f.b==r.b]
    if r.phase:g=g[g.phase==r.phase]
    col=('S' if r.s<0 else 'L')+('2' if r.c==2 else '')
    v=reference.measures(g.N.tolist(),g[col].tolist(),g['size'].tolist())
    a=t[(t.b==r.b)&(t.s==r.s)&(t.c==r.c)&(t.phase==r.phase)&(t.test=='weights')].iloc[0].value
    np.testing.assert_allclose(v,[r.value,a],atol=1e-12)
print('64 estimates and 352 Holm values matched')
