"""Optional independent checks with the two agent directories on PYTHONPATH."""
from portfolio_ref import weights as reference
from portfolio import pairs,schedule,scenario
from stability import blocks,path_metrics
import numpy as np


def check_weights():
    n=0
    worst=0.
    for _,nav in pairs():
        for i,plan in schedule(nav).items():
            past=nav.iloc[:i]
            r=past.groupby(past.index.to_period('M')).last().pct_change(fill_method=None).iloc[1:].values
            other=np.array(reference(*r.T.tolist()))
            if min(other)<-1e-10 or sum(other)>1+1e-10:
                raise ValueError('infeasible reference')
            error=abs(np.log1p(r@(4*plan[0])).sum()-np.log1p(r@other).sum())
            if not np.isfinite(error) or error>1e-8:
                raise ValueError((i,error))
            worst=max(worst,error)
            n+=1
    print(n,'joint objectives, maximum difference',worst)


def check_paths():
    from path_ref import metrics
    n=0
    for (_,cost,_),nav in pairs():
        r=scenario(nav,cost)[3]
        for x in r.T:
            paths=x[blocks(len(x),10000)]
            end,dd=path_metrics(paths)
            actual=np.array([metrics(p.tolist()) for p in paths])
            np.testing.assert_allclose(actual,np.column_stack([end,dd]),atol=1e-12,rtol=0)
            n+=len(paths)
    print(n,'portfolio paths')


def check_accounts():
    from path_ref import metrics
    import pandas as pd
    n=0
    data=pd.read_csv('../qt41-60/walk.csv').dropna(subset=['quarter'])
    for _,g in data.groupby('strategy_id'):
        if len(g)<3:
            continue
        g=g.sort_values(['exit','entry'],kind='stable')
        for s in [g.scaled,g.net*.25,g.net*g.quarter.mean()]:
            paths=(s.to_numpy()/1000)[blocks(len(g),10000)]
            end,dd=path_metrics(paths)
            actual=np.array([metrics(p.tolist()) for p in paths])
            np.testing.assert_allclose(actual,np.column_stack([end,dd]),atol=1e-12,rtol=0)
            n+=len(paths)
    print(n,'account paths')


if __name__=='__main__':
    check_weights()
    check_paths()
    check_accounts()
