"""Reproduce the 280 tests using public sums/counts. Optional independent Claude reference."""
from stats import *
import sys

def verify():
    t=read('tests.csv')
    m=[read(f'weekly{b}.csv',index_col=0) for b in (0,1)]
    for b,a in enumerate(m):
        assert len(a.columns.unique())==560 and a.index.is_unique and a.index.is_monotonic_increasing
        assert all(col.endswith(['.sum1','.n1','.sum0','.n0'][i%4]) for i,col in enumerate(a.columns))
    expected=inference(m)
    pd.testing.assert_frame_equal(t,expected,check_exact=False,atol=1e-8,rtol=1e-8)
    print('280/280 reproduziert')
    if '--claude' in sys.argv:
        import reference
        market=read('decisions.csv')
        for r in market[market.covered].itertuples():
            stage,v,a,l,s,p=reference.classify(r.n0,r.n1,r.n2,r.n,r.h)
            assert stage==r.stage and (l,s,p)==(r.long,r.short,r.pause)
            assert abs(float(v)-r.speed)<1e-12 and abs(float(a)-r.accel)<1e-12
        z=market[~market.covered]
        assert z.long.all() and z.short.all() and not z.pause.any()
        np.testing.assert_allclose(reference.holm(t.p.tolist()),t.holm,atol=1e-10)
        print('Claude',market.covered.sum(),'valid,',len(z),'unobserved, 280 adjusted p-values')
if __name__=='__main__':guard();verify()
