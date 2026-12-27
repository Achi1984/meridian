from pathlib import Path
import sys
import pandas as pd
import numpy as np
from copilot141 import stats
from portfolio141 import run


def verify(out):
    run(out,stats)
    keys=['era','bp','model']
    a,b=[pd.read_csv(out/name).set_index(keys,verify_integrity=True).sort_index()
         for name in ('portfolios.csv','marked.csv')]
    if len(a)!=20 or not a.index.equals(b.index):
        raise ValueError('incomplete')
    np.testing.assert_allclose(a.net,b.net,atol=1e-6,rtol=0)
    print('20 downside comparisons and marked terminal balances verified')


if __name__=='__main__':
    verify(Path(sys.argv[1]))
