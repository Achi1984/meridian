from rank import snapshot, ledgers, diagnostics, ID
import time_ref
import concentration_ref
import numpy as np

g=ledgers(snapshot())
for name,d in g.groupby(ID):
    x=diagnostics(d)
    a=concentration_ref.audit(d.sort_values('exit',kind='stable').net.tolist())
    b=time_ref.audit(list(zip(d.exit.tolist(),d.net.tolist())))
    np.testing.assert_allclose([x[k] for k in ('net','omit3','dd_units','days','green_days','omit_day','latter_half')],
                               [*a,*b],rtol=0,atol=1e-8,err_msg=name)
print(len(g),'trades,',g[ID].nunique(),'ledgers confirmed')
