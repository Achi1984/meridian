"""Static sleeves, no transfers. Risk estimator only sees pre-window marks."""
from math import fsum,isclose
from statistics import stdev


def combine(legs,hours):
    if not legs or any(w<=0 for w,r in legs) or fsum(w for w,r in legs)>1+1e-10:
        raise ValueError('invalid allocation')
    for w,r in legs:
        if len(r['curve'])!=hours or not isclose(r['net'],r['curve'][-1],abs_tol=1e-7):
            raise ValueError('incorrect time series')
    curve=[fsum(w*r['curve'][i] for w,r in legs) for i in range(hours)]
    peak=1000.
    dd=0.
    for x in curve:
        peak=max(peak,1000+x)
        dd=max(dd,100*(1-(1000+x)/peak))
    top=sorted((w*v for w,r in legs for v in r['top3']),reverse=True)[:3]
    result={k:fsum(w*r.get(k,0) for w,r in legs) for k in ('fees','slippage','funding','stress','net')}
    return dict(**result,dd=dd,curve=curve,top3=top,without3=result['net']-fsum(top),
                closed=sum(r['closed'] for w,r in legs),open=sum(r['open'] for w,r in legs))


def equal(rows,hours):
    return combine([(1/len(rows),r) for r in rows],hours)


def budget(calibration):
    values=[0.]+calibration['curve'][23::24]
    if len(values)!=61:
        raise ValueError('60 complete days required')
    daily=stdev(b-a for a,b in zip(values,values[1:]))
    return min(.8,10/daily) if daily else .8
