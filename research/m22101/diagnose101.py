"""Private diagnostics. No account data written to disk."""
from pathlib import Path
import sys
import pandas as pd
import numpy as np
from ledger101 import load

KEY=['symbol','side','at']
COMPONENTS=['gross','fee','credit','net','stress']


def diagnose(rows,reference=None):
    raw=pd.DataFrame(rows)
    if raw.duplicated(KEY+['account']).any() or not (raw['size']>0).all():
        raise ValueError('duplicate within account or invalid size')
    np.testing.assert_allclose(raw.gross-raw.fee+raw.credit,raw.net,rtol=0,atol=1e-7)
    raw['stress']=raw.net-raw.fee
    pct=100*raw[COMPONENTS].div(raw['size'],axis=0)
    d=raw.copy()
    d[COMPONENTS]=pct
    signals=d.groupby(KEY)[COMPONENTS].mean()
    if reference:
        values=reference(list(raw[KEY+['net','size']].itertuples(index=False,name=None)))
        if set(values)!=set(signals.index):
            raise ValueError('signal coverage')
        np.testing.assert_allclose([100*values[k] for k in signals.index],signals.net,rtol=0,atol=1e-10)
    matches=[]
    for name in ['v12-portfolio-5000','v12-corr-5000']:
        pairs=d[d.account=='v12-maker108'].merge(d[d.account==name],on=KEY+['exit'],
            validate='one_to_one',suffixes=('_maker','_basket'))
        delta=pairs.net_maker-pairs.net_basket
        matches.append(dict(basket=name,n=len(pairs),wins=int((delta>0).sum()),
            mean_pp=delta.mean(),gross_pp=(pairs.gross_maker-pairs.gross_basket).mean(),
            fee_saving_pp=(pairs.fee_basket-pairs.fee_maker).mean(),
            funding_pp=(pairs.credit_maker-pairs.credit_basket).mean()))
    kinds=[]
    for unit,g in [('row',pct),('signal',signals)]:
        losses=g.net<0
        kinds.append(dict(unit=unit,n=len(g),losses=int(losses.sum()),
            gross_loss=int((losses&(g.gross<0)).sum()),
            nonnegative_gross=int((losses&(g.gross>=0)).sum()),
            fees_decisive=int((losses&(g.gross+g.credit>=0)).sum()),
            negative_stress=int((g.stress<0).sum()),**g.mean().to_dict()))
    by_symbol=signals.groupby(level=0).sum()
    by_symbol['n']=signals.groupby(level=0).size()
    by_symbol['contribution_pp']=by_symbol.net/len(signals)
    sizes=raw.groupby(KEY).size()
    return dict(times=raw['at'].nunique(),exit_groups=raw.groupby(KEY+['exit']).ngroups,
                histogram=sizes.value_counts().to_dict(),kinds=pd.DataFrame(kinds),
                symbols=by_symbol.sort_values('contribution_pp'),pairs=pd.DataFrame(matches),
                accounts=raw.groupby('account')[COMPONENTS].sum().sort_values('net'))


if __name__=='__main__':
    from claude101 import group
    for name,result in diagnose(load(Path(sys.argv[1])),group).items():
        print(name,result.to_string() if hasattr(result,'to_string') else result)
