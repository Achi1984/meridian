"""One-minute passive entry and paired execution effects."""
from decimal import Decimal as D, ROUND_FLOOR, ROUND_CEILING
from math import fsum,isfinite


def passive(side,opening,low,high,tick):
    o,l,h,k=[D(str(v)) for v in (opening,low,high,tick)]
    if not all(v.is_finite() for v in (o,l,h,k)) or side not in (-1,1) or not 0<l<=o<=h or k<=0:
        raise ValueError('bad input')
    q=(o*(1-D(int(side))*D('.0002'))/k).to_integral_value(rounding=ROUND_FLOOR if side==1 else ROUND_CEILING)*k
    if q<=0:
        raise ValueError('bad limit')
    return float(q) if (l<q if side==1 else h>q) else None


def net(side,entry,exit,notional,paid,entry_bp,exit_bp):
    if (not all(isfinite(x) for x in (entry,exit,notional,paid,entry_bp,exit_bp)) or
        min(entry,exit,notional)<=0 or min(entry_bp,exit_bp)<0 or side not in (-1,1)):
        raise ValueError('invalid leg')
    return notional*(side*(exit/entry-1)-(entry_bp+exit_bp*exit/entry)/10000)-paid


def paired(g):
    taken=g[g.filled==1]
    missed=g[g.filled==0]
    best=g.maker.max()
    return dict(n=len(g),fills=len(taken),wins_missed=int((missed.taker>0).sum()),
                losses_avoided=int((missed.taker<0).sum()),
                missed=missed.taker.clip(lower=0).sum(),avoided=-missed.taker.clip(upper=0).sum(),
                taker=g.taker.sum(),matched=taken.taker.sum(),same_fee=taken.same_fee.sum(),
                maker=g.maker.sum(),delta=g.maker.sum()-g.taker.sum(),
                maker_no_best=g.maker.sum()-max(0,best))
