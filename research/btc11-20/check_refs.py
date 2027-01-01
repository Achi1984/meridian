import numpy as np
from follow import setup, states, entries, ledger
import algo_ref
import regime_ref

btc,bars,first,last=setup()
dates=btc.loc['2025-12':].index
orig=btc.loc[:dates[0]].iloc[-21:].index[0]
np.testing.assert_equal(regime_ref.states(btc.loc[orig:].tolist())[20:],states(btc).tolist())
ids=entries(bars,first,last)
if ids!=algo_ref.entries(bars.to_dict('records'),first,last):
    raise ValueError('entry discrepancy')
d=ledger(btc,bars,first,last)
for lag in ('0','30'):
    for bp in (7,14):
        calc=[regime_ref.net(a,b,f,bp) for a,b,f in zip(d['in'+lag],d['out'+lag],d['fund'+lag])]
        np.testing.assert_allclose(calc,d[f'r{lag}_{bp}'],rtol=0,atol=1e-12)
print(len(dates),'states,',len(d),'entries,',4*len(d),'net results agree')
