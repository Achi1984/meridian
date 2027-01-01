"""Optional checks against agent-provided implementations."""
import numpy as np
from study100 import history,align,metrics,factors,pairs
from weekly_ref import factors as claude
from pair_ref import metrics as copilot


def verify():
    frames=history()
    decisions=cases=0
    for frame in frames.values():
        for label in ('net','stress'):
            x=frame[label].tolist()
            ref=np.array(claude(x),dtype=float)
            np.testing.assert_allclose(factors(x),ref,atol=1e-10,rtol=0,equal_nan=True)
            decisions+=np.isfinite(ref).sum()
    for (era,cost,lag),nav in pairs():
        if era!='late':
            continue
        aligned=align(nav,frames['raw'].index)
        for frame in frames.values():
            for model in nav.columns:
                a=aligned[model].tolist()
                b=frame['net' if cost=='base' else 'stress'].tolist()
                x=metrics(a,b)
                np.testing.assert_allclose([x['common_losses'],x['end_usd'],x['dd_pct']/100],
                                           copilot(a,b),atol=1e-8,rtol=0)
                cases+=1
    print(decisions,'Kelly decisions,',cases,'paired paths')


if __name__=='__main__':
    verify()
