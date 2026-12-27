"""Run with the four reference modules on PYTHONPATH."""
from pathlib import Path
from tempfile import TemporaryDirectory
from collections import Counter
import income,weights,matched,scale
import numpy as np
import replay as r

counts = Counter()
original = r.income,r.weights,r.matched,r.scale


def interest(cash,rate,days,model):
    result = original[0](cash,rate,days,model)
    if model in ('RE141','RE134'):
        check = income.income(max(0.,cash),float(rate),days)[model=='RE134']
        if abs(check-result)>1e-10:
            raise ValueError('income')
        counts['interest'] += 1
    return result


def allocation(q,model):
    w = original[1](q,model)
    if model in ('RE142','RE143'):
        np.testing.assert_allclose(np.r_[w,1-w.sum()],weights.weights(q,model),atol=1e-12)
        counts['allocations'] += 1
    return w


def reference(q,filtered):
    result = original[2](q,filtered)
    np.testing.assert_allclose(result,matched.matched(q.tolist(),filtered),rtol=0,atol=1e-12)
    counts['matched'] += len(result)
    return result


def risk(q,returns):
    result = original[3](q,returns)
    np.testing.assert_allclose(result,scale.scale(float(q),returns.tolist()),rtol=0,atol=1e-12)
    counts['scale'] += 1
    return result


if __name__=='__main__':
    r.income,r.weights,r.matched,r.scale = interest,allocation,reference,risk
    with TemporaryDirectory() as folder:
        r.run(Path(folder))
        for f in Path(folder).glob('*.csv'):
            if f.read_bytes()!=Path(f.name).read_bytes():
                raise ValueError(f.name)
            counts['tables'] += 1
    print(counts)
