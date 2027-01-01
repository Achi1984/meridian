import numpy as np
from loss_ref import losses
from kelly_ref import size, wealth
from speed import DELAYS, sizes, reprice, base, stats, load, capped

d=base()
p,f=load()
n=0
for lag in DELAYS:
    r=reprice(d,p,f,lag)
    for g in (r,r[r.state==1]):
        t=g.time.to_numpy()+np.timedelta64(lag,'m')
        for bp in (7,14):
            x=g[f'r{bp}'].to_numpy()
            w=sizes(t,x)
            test=[size([float(x[j]) for j in range(i) if t[j]+np.timedelta64(120,'m')<t[i]]) for i in range(len(t))]
            np.testing.assert_allclose(w,test,rtol=0,atol=1e-10)
            np.testing.assert_allclose(capped(x,w)[-1],wealth(x.tolist(),test),rtol=0,atol=1e-7)
            a=stats(x,t)
            np.testing.assert_allclose(losses(x.tolist()),[a['loss_streak'],a['dd']/100,1000*(1+a['pct']/100)],rtol=0,atol=1e-7)
            n+=len(w)
print(n,'weights, 24 Kelly paths and 24 loss summaries agreed')
