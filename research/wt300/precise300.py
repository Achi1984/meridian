"""Diagnostic only. Exact decimal boundary check for tick-aligned bars."""
from decimal import Decimal as D

def precise(frames,d,secure):
    p=D(str(frames[0][0]))
    sign=D(d)
    take=p*D('0.025')
    threshold=p*D('0.015')
    floor=-threshold
    for i,bar in enumerate(frames):
        o,h,l=[(D(str(z))-p)*sign for z in bar]
        if o<=floor:return i,float(p+sign*o)
        if o>=take:return i,float(p+sign*take)
        if min(h,l)<=floor:return i,float(p+sign*floor)
        if max(h,l)>=take:return i,float(p+sign*take)
        if secure and max(h,l)>=threshold:floor=p*D('0.005')
    return None
