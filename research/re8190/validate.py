"""Optional validation with reference modules on PYTHONPATH."""
from pathlib import Path
from collections import Counter
import math
import numpy as np
import portfolio as p
import orders, inverse, core

counts = Counter()
solver, inv, target = p.solve, p.inverse, p.core


def cost_check(v,c,w,f,k):
    total = solver(v,c,w,f,k)
    # Remove sub-ulp normalization drift for the reference's strict budget check.
    ref = orders.solve(v.tolist(),c,(w/max(1.,math.fsum(w))).tolist(),f,k)
    if abs(total-ref)>1e-8:
        raise ValueError('cost drift')
    counts['trades'] += 1
    return total


def inv_check(sample):
    w = inv(sample)
    np.testing.assert_allclose(w,inverse.weights(sample.T.tolist()),rtol=0,atol=1e-12)
    counts['years'] += 1
    return w


def core_check(active):
    w = target(active)
    np.testing.assert_allclose(w,core.weights(list(map(bool,active))),rtol=0,atol=1e-12)
    counts['months'] += 1
    return w


def phase_check(fn):
    c = p.load()[0]
    for start,end in p.ERAS.values():
        d = c.loc[start:end].index
        ix = (c.index.get_indexer(d[~d.to_period('M').duplicated()])-1).tolist()
        x = c.SPY.tolist()
        for gradual in [True,False]:
            np.testing.assert_array_equal(p.levels(x,ix,gradual),fn(x,ix,gradual))
            counts['steps'] += len(ix)


if __name__=='__main__':
    files = [Path(s+'.csv') for s in ('results','ranking','targets','events','btc_results')]
    before = [f.read_bytes() for f in files]
    p.solve,p.inverse,p.core = cost_check,inv_check,core_check
    p.run()
    if [f.read_bytes() for f in files]!=before:
        raise ValueError('output drift')
    print(counts)
