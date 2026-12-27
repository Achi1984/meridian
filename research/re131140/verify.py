"""Cross-check against agent modules without writing to reference tables."""
from pathlib import Path
from tempfile import TemporaryDirectory
from collections import Counter
import numpy as np
import run,engine
import pandas as pd
import annual,sweep,targets,saver

counts = Counter()
original = engine.transfer


def checked(model,year,trend,wallet):
    result = original(model,year,trend,wallet)
    if model=='RE133':
        reference = sweep.sweep(wallet,bool(trend),bool(year))
    elif model=='RE131':
        reference = annual.annual(0,0,year,wallet)[1],0.
    else:
        return result
    np.testing.assert_array_equal(result,reference)
    counts[model] += 1
    return result


def audit(profit,eq,dd,dep,raw):
    result = saver.metrics(raw.tolist(),dep.tolist())
    np.testing.assert_allclose(result,[profit,eq.iloc[-1],dd],rtol=0,atol=1e-8)
    counts['savings'] += 1
    counts['days'] += len(raw)


if __name__=='__main__':
    engine.transfer = checked
    with TemporaryDirectory() as tmp:
        folder = Path(tmp)
        run.run(folder,audit)
        for f in folder.glob('*.csv'):
            if f.read_bytes()!=Path(f.name).read_bytes():
                raise ValueError(f.name)
            counts['tables'] += 1
        for r in pd.read_csv(folder/'targets.csv').itertuples():
            pair = targets.targets(r.risk,r.breadth,r.corr63,r.corr252)
            np.testing.assert_array_equal(pair,(r.RE134,r.RE135))
            np.testing.assert_equal(annual.annual(r.corr63,r.corr252,False,0)[0],r.RE131)
            counts['months'] += 1
    print(counts)
