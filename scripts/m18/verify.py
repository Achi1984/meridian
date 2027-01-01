"""Reproduce all 48 tests from published weekly sums and counts. No private inputs."""
import numpy as np
from features import guard
from study import read,resample,holm

def verify():
    guard()
    published=read('tests.csv')
    actual=[]
    for b in (0,1):
        m=read(f'matrix{b}.csv',index_col=0)
        assert m.shape==((109,153)[b],96)
        names=[(b,*c.split('.')[:3]) for c in m.columns[::4]]
        assert m.index.is_unique and m.index.is_monotonic_increasing
        assert np.isfinite(m.to_numpy()).all()
        assert all(m.columns[i].endswith(('.sum1','.n1','.sum0','.n0')[i%4]) for i in range(96))
        actual.extend(resample(m.to_numpy(),names,b))
    assert len(actual)==len(published)==48
    for row,ref in zip(actual,published.itertuples(index=False)):
        assert tuple(row[:4])==ref[:4]
        np.testing.assert_allclose(row[4:],ref[4:-1],atol=1e-8,equal_nan=True)
    np.testing.assert_allclose(holm([r[-1] for r in actual]),published.holm,atol=1e-8)
    print("48/48 tests match")
if __name__=='__main__':verify()
