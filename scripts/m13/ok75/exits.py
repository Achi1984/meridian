"""Fractional fills of a fixed short. Only completed turnover enters sizing."""
from math import isfinite

def slices(amount,prices,vol,end,partial,mode):
    if mode not in ('instant','equal','liquid') or not (0<amount<1e10 and 1<=end<=7200):
        raise ValueError('scope')
    if partial is not None and not 0<partial<end: raise ValueError('partial')
    due={end}
    if partial: due.add(partial)
    if mode!='instant': due.update(range(7195 if mode=='liquid' else 7196,end))
    left=amount
    out=[]
    for j in sorted(due):
        if left<=0: break
        if not 0<prices[j]<float('inf'): raise ValueError('fill price')
        before=left
        if j==end: left=0.
        else:
            if j==partial: left=min(left,amount/2)
            if mode=='equal' and j>=7196: left-=left/(7201-j)
            if mode=='liquid' and j>=7195:
                v=vol[j-1]
                if v is not None and isfinite(v) and v>0: left=max(0.,left-.01*v/prices[j])
        if before>left: out.append((j,before-left))
    return out
