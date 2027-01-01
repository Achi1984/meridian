"""Optional independent implementations from #3482 and #3483."""
import math
from kelly import datasets,audit,ID
from research import pairs
from kelly_ref import fraction
from proxy_ref import proxy


def verify():
    d,p=audit(*datasets())
    n=0
    for name,g in p.groupby(ID):
        expected=fraction((g.net/1000).tolist())
        if not math.isclose(expected,d.loc[d[ID]==name,'full'].item(),abs_tol=1e-10):
            raise ValueError(name)
        for t in g.dropna(subset=['quarter']).itertuples():
            prev=g[g.exit<t.entry]
            if not math.isclose(fraction((prev.net/1000).tolist())/4,t.quarter,abs_tol=1e-10):
                raise ValueError('prior trades')
            n+=1
    a=pairs()
    for t in a.itertuples():
        for bp in (7,14):
            expected=proxy(t.entry,t.exit,t.side,t.funding,bp)
            if not math.isclose(expected,getattr(t,'proxy'+str(bp)),abs_tol=1e-10):
                raise ValueError('execution')
    print(p.strategy_id.nunique(),'series',n,'prior-only sizes',2*len(a),'proxies')


if __name__=='__main__':
    verify()
