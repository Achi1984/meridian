"""M19.144. Screen realized long versus short components and a 50% cash control."""
from datetime import datetime, timezone
from math import fsum
from statistics import correlation

from history import guard
from portfolio120 import monday, WEEK
from weeks import weekly, top5


def _corr(a,b,keys):
    x = [a.get(k,0.) for k in keys]
    y = [b.get(k,0.) for k in keys]
    if len(set(x))<2 or len(set(y))<2:
        return None
    return correlation(x,y)


def _without(d):
    if len(d)<=5:
        return None
    excluded = set(top5(d))
    return fsum(v for k,v in d.items() if k not in excluded)


def _parts(orders,start,stop,allowed):
    result = {k:[] for k in allowed}
    for (side,entry),parts in orders.items():
        guard(entry)
        if side not in allowed:
            raise ValueError('unexpected side')
        for end,_,pnl in parts:
            guard(end)
            if end<=entry:
                raise ValueError('exit before entry')
            if start<=end<stop:
                result[side].append((end,pnl))
    return result


def compare(orders,reserve,start,stop):
    """Use exit time in [start,stop). Joint activity includes zero-PnL closes."""
    if type(start) is not int or type(stop) is not int or not 0<=start<stop:
        raise ValueError('invalid period')
    guard(stop-1)
    grid = [datetime.fromtimestamp(t/1000,timezone.utc).isocalendar()[:2]
            for t in range(monday(start),stop,WEEK)]
    parts = _parts(orders,start,stop,('long','short'))
    longs,shorts = weekly(parts['long']),weekly(parts['short'])
    control = weekly(_parts(reserve,start,stop,('long',))['long'])
    mix = weekly(parts['long']+parts['short'])
    both = sorted(longs.keys() & shorts.keys())
    losses = [k for k,v in longs.items() if v<0]
    m,r = _without(mix),_without(control)
    total,res,short = map(fsum,(mix.values(),control.values(),shorts.values()))
    return dict(weeks=len(grid),long_weeks=len(longs),short_weeks=len(shorts),
                joint_weeks=len(both),corr_all=_corr(longs,shorts,grid),
                corr_joint=_corr(longs,shorts,both),long_loss_weeks=len(losses),
                helped=sum(shorts.get(k,0)>0 for k in losses),
                offset=sum(mix[k]>=0 for k in losses),
                joint_losses=sum(shorts.get(k,0)<0 for k in losses),
                short_total=short,reserve_total=res,mix_total=total,
                mix_minus_reserve=total-res,residual_sizing=fsum(longs.values())-res,
                mix_ex5=m,reserve_ex5=r,ex5_delta=m-r if m is not None and r is not None else None,
                top5_overlap=len(set(top5(longs)) & set(top5(shorts))),
                mix_reserve_overlap=len(set(top5(mix)) & set(top5(control))))
