"""Cross-check year effects, independent weights and archived reference trades."""
from pathlib import Path
import sys
import pandas as pd
import numpy as np
import analysis23,claude01,copilot41


def run(out):
    g=pd.read_csv(out/'paths.csv',float_precision='round_trip')
    ref=pd.read_csv(Path(__file__).resolve().parents[1]/'m22151/signals.csv')
    ref=ref[ref.family=='rotation'].copy()
    ref['entry']=pd.to_datetime(ref.entry,utc=True).astype('int64')//1000000
    ref=ref.set_index(['era','entry','symbol'])
    venues=pd.read_csv(out/'venues.csv').set_index(['period','bp'])
    cols={'OKX':'okx_net','Binance':'binance_native_net','reprice':'binance_fixed_net'}
    for (m,bp),d in g.groupby(['market','bp']):
        if m in ('early','OKX'):
            for r in d.itertuples():
                np.testing.assert_allclose(r.base,ref.at[(m,r.entry,r.symbol),'base_'+str(bp)],atol=1e-7,rtol=0)
        if m in cols:
            np.testing.assert_allclose(d.base.sum(),venues.at[('all',bp),cols[m]],atol=1e-6,rtol=0)
    weights=[copilot41.weight(x) for x in g[['p'+str(i) for i in range(21)]].values.tolist()]
    np.testing.assert_allclose(weights,g.w,atol=1e-10,rtol=0)
    analysis23.run(out,claude01.split)
    if len(pd.read_csv(out/'effects.csv'))!=24 or len(g)!=1342:
        raise ValueError('incomplete')
    print('1342 weights, 644 M22 references, 6 venue totals and 24 comparisons reconciled')


if __name__=='__main__':
    run(Path(sys.argv[1]))
