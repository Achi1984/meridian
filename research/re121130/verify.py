"""Recompute with external reference checks. See README for the required PRs."""
from collections import Counter
from pathlib import Path
import numpy as np
import experiment121 as e
import band,corr,filter125,flows

original = e.decide,e.exposure,e.average,e.index
counts = Counter()


def decide(prev,target,weights):
    result = original[0](prev,target,weights)
    assert result==band.decide(prev,target,weights.tolist())
    counts['band'] += 1
    return result


def exposure(breadth,trend):
    result = original[1](breadth,trend)
    np.testing.assert_array_equal(result,filter125.exposure(list(breadth),trend.tolist()))
    counts['exposure'] += len(result)
    return result


def average(sample):
    result = original[2](sample)
    np.testing.assert_allclose(result,corr.average(sample.T.tolist()),rtol=0,atol=1e-12)
    counts['correlation'] += 1
    return result


def index(values,deposits):
    result = original[3](values,deposits)
    np.testing.assert_allclose(result,flows.index(values.tolist(),deposits.tolist()),rtol=1e-12)
    counts['days_savings' if deposits.sum() else 'days_single'] += len(result)
    return result


if __name__=='__main__':
    files = [Path(k+'.csv') for k in ('scores','savings','rank','signals','bootstrap','events','combined')]
    old = [f.read_bytes() for f in files]
    e.decide,e.exposure,e.average,e.index = decide,exposure,average,index
    e.run()
    if old!=[f.read_bytes() for f in files]:
        raise ValueError('output drift')
    print(counts)
