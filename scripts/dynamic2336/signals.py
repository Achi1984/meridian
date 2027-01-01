"""Minute i represents [i,i+1). All returned times are exit minutes."""
import numpy as np

def first(mask):
    return int(mask.argmax()) if mask.any() else None

def exits(a,x,y,dist,oi,fund):
    o,h,l,c,v,b=a.T
    assert o[0]==x and np.all(h>=o) and np.all(l<=o) and np.all(l>0)
    opens=np.r_[o,y]
    hold=(len(o),y,'hold')
    def stop(bound,name):
        levels=np.broadcast_to(bound,h.shape)
        i=first(h>=levels*(1-1e-13))
        if i is None: return hold
        return i+1,max(levels[i],o[i],opens[i+1]),name
    fixed=stop(x*1.1,'fixed')
    vol=stop(x*(1+dist),'vol')
    prior=np.r_[np.inf,np.minimum.accumulate(l)[:-1]]
    trail=stop(np.where(prior<=x*.90*(1+1e-13),prior*1.05,np.inf),'trail')
    squeeze=hold
    if oi>0 or fund<0:
        def rolling(z):
            s=np.r_[0.,np.cumsum(z)]
            return s[60:]-s[:-60]
        turnover=rolling(v)
        k=first((turnover>0)&(rolling(b)>=turnover*.60)&(c[59:]>=o[:-59]*1.03))
        if k is not None and k+61<len(o):
            squeeze=(k+61,opens[k+61],'squeeze')
    # Price stops take precedence over a simultaneous scheduled market exit.
    combo=min((vol,trail,squeeze),key=lambda p:(p[0],-p[1]))
    return dict(hold=hold,fixed=fixed,vol=vol,squeeze=squeeze,depth=hold,trail=trail,eth=hold,combo=combo)

def weights(rule,depth,phase):
    budget=min(100,max(0,depth*.001)) if rule in ('depth','combo') else 100
    hedge=.5 if rule in ('eth','combo') and phase=='up' else 0
    return budget/(1+hedge),budget*hedge/(1+hedge)

def result(x,y,alt,eth,ex,ey,f,g):
    gross=alt*(1-y/x+f)+eth*(ey/ex-1-g)
    cost=.001*(alt*(1+y/x)+eth*(1+ey/ex))
    return gross-cost,cost
