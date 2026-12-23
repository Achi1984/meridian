"""Signal indices are executable opens, after one full minute of latency."""
import numpy as np

def triggers(a,dist):
    if len(a)==0: return None,None
    o,h,l,c,v,b=np.asarray(a,dtype=float).T
    if not np.isfinite(a).all() or np.any(o<=0) or np.any(c<=0) or np.any(v<0) or np.any(b<0):
        raise ValueError('bad bar')
    def first(mask,offset):
        hits=np.flatnonzero(mask)
        if len(hits) and hits[0]+offset<len(o):
            return int(hits[0]+offset)
        return None
    part=first(c<=o[0]*(1-dist),2)
    if len(o)<32: return None,part
    def rolling(x):
        return np.convolve(x,np.ones(15),'valid')
    total=rolling(v)
    cur,prior=total[15:],total[:-15]
    mask=((c[29:]>=1.03*o[15:-14]) &
          (c[29:]/o[25:-4]>c[24:-5]/o[20:-9]) &
          (prior>0)&(cur>=2*prior)&(rolling(b)[15:]>=.6*cur))
    return first(mask,31),part

def schedule(s,t,price,why,trigger,squeeze,half):
    alarm,part=trigger
    if squeeze and alarm is not None and alarm<t:
        t,price,why=alarm,s.price[alarm],'squeeze'
    return t,price,why,part if half and part is not None and part<t else None
