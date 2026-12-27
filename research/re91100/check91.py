"""Optional cross-check with the four reference modules on PYTHONPATH."""
from pathlib import Path
from collections import Counter
import numpy as np
import pandas as pd
import study91 as s
import gold, mix, levels, btc

counts = Counter()
original = s.combine,s.gold,s.paths,s.trade


def combine(a,b):
    v = original[0](a,b)
    np.testing.assert_array_equal(v,mix.combine([500]+a.tolist(),[500]+b.tolist())[1:])
    counts['balances'] += len(v)
    return v


def check_gold(q):
    v = original[1](q)
    np.testing.assert_allclose(np.r_[v[:3],1-v.sum()],gold.weights(q),atol=1e-12)
    counts['gold'] += 1
    return v


def paths(x,m,b):
    v = original[2](x,m,b)
    ref = levels.paths(x.tolist(),list(m),[None if pd.isna(k) else k for k in b])
    np.testing.assert_array_equal(v,ref)
    counts['quotas'] += 2*len(m)
    return v


def trade(*args):
    v = original[3](*args)
    if max(abs(x-y) for x,y in zip(v,btc.trade(*args)))>1e-10:
        raise ValueError('trade')
    counts['btc'] += 1
    return v


if __name__=='__main__':
    files = list(Path('.').glob('*_91.csv'))
    assert len(files)==5
    snapshots = [x.read_bytes() for x in files]
    s.combine,s.gold,s.paths,s.trade = combine,check_gold,paths,trade
    s.run()
    if [x.read_bytes() for x in files]!=snapshots:
        raise ValueError('output drift')
    print(counts)
