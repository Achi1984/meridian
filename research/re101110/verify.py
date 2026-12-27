"""Optional external checks. Requires reference modules from the issues in README."""
import numpy as np
import pandas as pd
from pathlib import Path
import run101 as r
import chain,trend,budget,bread

original = r.chain,r.factors
count = [0,0]


def check_chain(x,y):
    v = original[0](x,y)
    other = chain.extend(list(x.items()),list(y.items()))
    np.testing.assert_allclose(v,[p for t,p in other],rtol=1e-11)
    ref = trend.flags(v.tolist())
    np.testing.assert_array_equal(r.flags(v),ref)
    count[0] += len(v)
    return v


def check_scale(a,b):
    v = original[1](a,b)
    np.testing.assert_allclose(v,budget.factors(a.tolist(),b.tolist()),rtol=1e-12)
    count[1] += 1
    return v


if __name__=='__main__':
    files = [Path(k+'.csv') for k in ('control','main','new','year','risk','rank')]
    old = [p.read_bytes() for p in files]
    c = r.p.load()[0]
    b = pd.read_csv('../re5665/breadth.csv',index_col=0,parse_dates=True).breadth
    for start,end in r.s.ERAS.values():
        dates = c.loc[start:end].index
        m = c.index.get_indexer(dates[~dates.to_period('M').duplicated()])-1
        data = [None if pd.isna(x) else x for x in b.reindex(c.index[m])]
        raw,answer = r.s.paths(c.SPY,m,data)
        assert answer==bread.adjust(raw.tolist(),data)
    r.chain,r.factors = check_chain,check_scale
    r.run()
    assert [p.read_bytes() for p in files]==old
    print(count)
