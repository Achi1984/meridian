"""Cross-check exported account ledgers independently of the replay."""
from pathlib import Path
import pandas as pd
import numpy as np

def audit():
    table=pd.read_csv('results.csv')
    assert len(table)==48 and not table.duplicated(['rule','bps','slip','omit']).any()
    for r in table.query('not omit and bps==7').itertuples():
        x=pd.read_csv(r.rule+'.csv')
        assert len(x)==r.n and not x.duplicated(['day','coin']).any()
        assert (x.day<'2026-11-26').all()
        assert (x.hour<120).sum()==r.stops
        np.testing.assert_allclose(x.net.sum(),r.net,rtol=0,atol=.001)
        weeks=x.groupby(pd.to_datetime(x.day).dt.strftime('%G-%V')).net.sum()
        np.testing.assert_allclose(weeks.sum()-weeks.clip(lower=0).nlargest(5).sum(),
                                   r.ex5weeks,atol=.001,rtol=0)
    for left,right in [('price.csv','../m1490/trades_stop.csv'),('fixed.csv','vol.csv')]:
        x,y=map(pd.read_csv,[left,right])
        cols=['coin','day','hour']
        pd.testing.assert_frame_equal(x[cols],y[cols])
        scaled=x.net if left=='price.csv' else x.net*y.nominal/250
        np.testing.assert_allclose(scaled,y.net,rtol=0,atol=.000003)
    print('48 scenarios, eight ledgers, baseline and sizing pairs OK')

if __name__=='__main__':
    audit()
