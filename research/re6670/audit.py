"""Cross-check every account against independent implementations."""
import numpy as np
import pandas as pd
import study, risk66, weekly70, windows68

def audit():
    hist,source=study.main()
    weights=pd.read_csv('weights.csv',parse_dates=['first_day'])
    for row in weights.itertuples():
        x=source[row.symbol]
        past=x[x.index<row.first_day].tail(252)
        assert len(past)==252
        np.testing.assert_allclose(risk66.weight(past.gross.tolist(),past.benchmark.tolist()),row.fraction,rtol=0,atol=1e-10)
    keys='symbol era cost model'.split()
    scores=pd.read_csv('scores.csv').set_index(keys)
    roll=pd.read_csv('rolling.csv').set_index(keys).sort_index()
    count=0
    for key,eq in hist.items():
        dates=eq.index.date.tolist()
        assert eq.index.is_unique and eq.index.is_monotonic_increasing
        assert len(eq.index.to_period('M').unique())==len(pd.period_range(eq.index.min(),eq.index.max(),freq='M'))
        values=eq.tolist()
        ref=weekly70.adjusted(dates,values)
        np.testing.assert_allclose(ref,scores.loc[key,'no5_mtm'],rtol=0,atol=1e-8)
        out=windows68.windows(dates,values)
        rows=roll.loc[key]
        assert list(zip(rows.start,rows.end))==[a[:2] for a in out]
        np.testing.assert_allclose(rows.ret,[a[2] for a in out],rtol=0,atol=1e-9)
        count+=len(out)
    assert (len(weights),len(hist),count)==(24,56,3388)
    print('OK',len(weights),'weights,',len(hist),'weekly adjustments,',count,'windows')

if __name__=='__main__':audit()
