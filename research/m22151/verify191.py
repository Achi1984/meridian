"""Reconcile signal flags and prices with independent reference functions."""
from collections import Counter
import json
from pathlib import Path
import sys
import pandas as pd
import numpy as np
import claude161,copilot181,rotation151,compare191,algo151


def verify(root,source,out):
    counts=Counter()
    def audit(kind,value,*args):
        if kind=='flags':
            if value!=tuple(claude161.flags(*args)):
                raise ValueError('flags')
        elif kind=='net':
            if abs(value-copilot181.net(*args))>1e-8:
                raise ValueError('net')
        counts[kind]+=1
    rotation151.run(root,source,out,audit)
    raw=json.loads((root/'m194/ALGO_bars.json').read_bytes())
    bars={r['time']:r for r in raw['bars'] if r['time']<algo151.STOP}
    rates={int(t):r for t,r in raw['rates'].items() if int(t)<algo151.STOP}
    for r in pd.read_csv(out/'algo_rows.csv').itertuples():
        t=r.entry-algo151.FIVE
        seq=[bars[u] for u in range(t-97*algo151.Q,t,algo151.Q)]
        flags=claude161.flags([x['high'] for x in seq],[x['close'] for x in seq])
        for x,y in zip((r.failed,r.tired),flags,strict=True):
            if not pd.isna(x) and x!=y:
                raise ValueError('ALGO flags')
        counts['algo_flags']+=1
        series=json.loads((root/'m195/paths'/f'{t}.json').read_bytes())
        prices={x['time']:x['open'] for x in series if r.entry<=x['time']<=r.exit}
        for a,sign,v in [(r.entry,1,r.base),(r.entry+algo151.Q,1,r.delay),(r.entry,-1,r.short)]:
            funding=sum(rates.get(k,0.)*p for k,p in prices.items() if a<k<=r.exit)
            audit('net',v,prices[a],prices[r.exit],funding,r.bp,sign)
    if counts!=dict(flags=644,algo_flags=232,net=2628):
        raise ValueError(counts)
    compare191.run(out)
    g=pd.read_csv(out/'comparison.csv')
    if len(g)!=48 or len(g[g.rule=='base'])!=8:
        raise ValueError('coverage')
    np.testing.assert_allclose(g[g.rule.isin(['tired','failed','both'])].eval(
        'delta-avoided_loss+missed_gain'),0,atol=1e-7)
    prior=pd.read_csv(Path(__file__).resolve().parents[1]/'m20181/hurdle186.csv').set_index(['period','bp'])
    for row in g[(g.family=='rotation')&(g.rule=='base')].itertuples():
        np.testing.assert_allclose([row.n,row.net],prior.loc[(row.era,row.bp),['n','all_net']].astype(float),
                                   rtol=0,atol=1e-6)
    print(dict(counts),'all paired comparisons reconciled')


if __name__=='__main__':
    verify(*map(Path,sys.argv[1:]))
