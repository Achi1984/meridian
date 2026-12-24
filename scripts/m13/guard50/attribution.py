"""Descriptive decomposition at fixed baseline notionals, no new rules."""
import pandas as pd
import numpy as np


def decompose(f):
    b=f[f['mode']=='base'].set_index(['coin','day'],verify_integrity=True)
    rows=[]
    for mode in ('depth','funding','combined'):
        a=f[f['mode']==mode].set_index(['coin','day'],verify_integrity=True)
        if not a.index.isin(b.index).all():
            raise ValueError('additional positions require separate treatment')
        x=b.loc[a.index]
        removed=b.loc[b.index.difference(a.index)]
        delta=a.net*x.amount/a.amount-x.net
        allowed=a.before.where(a.amount==a.before,a.depth*.01)
        np.testing.assert_allclose(allowed,a.amount,atol=1e-8)
        frozen=x.amount.copy()
        if mode!='funding':
            frozen=np.minimum(frozen,.01*a.depth)
        wk=pd.to_datetime(delta.index.get_level_values('day')).to_period('W-SUN')
        best_weeks=delta.groupby(wk).sum().nlargest(5).clip(lower=0).sum()
        size_change=(a.net*(frozen-x.amount)/a.amount).sum()
        drift=(a.net*(a.amount-frozen)/a.amount).sum()
        change=a.net.sum()-b.net.sum()
        np.testing.assert_allclose(change,delta.sum()+size_change+drift-removed.net.sum(),atol=1e-7)
        rows.append(dict(mode=mode,change=change,missing_depth=removed.depth.isna().sum(),
            missing_effect=-removed.net[removed.depth.isna()].sum(),
            below_minimum_effect=-removed.net[removed.depth.notna()].sum(),
            direct=delta.sum(),direct_ex5weeks=delta.sum()-best_weeks,
            direct_ex5trades=delta.sum()-delta.nlargest(5).clip(lower=0).sum(),
            funding_component=(a.funding*x.amount/a.amount-x.funding).sum(),
            better=(delta>1e-7).sum(),worse=(delta< -1e-7).sum(),cap_effect=size_change,
            sizing_path=drift))
    return pd.DataFrame(rows)


if __name__=='__main__':
    data=pd.read_csv('fills.csv')
    decompose(data[data.scenario=='normal']).to_csv('attribution.csv',index=False,float_format='%.8f')
