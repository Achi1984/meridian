"""Simultaneous gross notional reservation, no trade routing or PnL."""
from decimal import Decimal as D

def capacity(asof,positions,requests,budget=1000):
    """positions is a complete map of QF legs and one momentum arm.
    Requests are simultaneous additional target notionals. Ignore direction for capacity.
    """
    required={'ALGO-120','ALGO-240','WLD','momentum'}
    if set(positions)!=required or not set(requests)<=required:
        raise ValueError('incomplete coverage')
    if any(t!=asof for t,_ in positions.values()):
        raise ValueError('asynchronous coverage')
    values=[D(str(v)) for _,v in positions.values()]
    wanted={k:D(str(v)) for k,v in requests.items()}
    cap=D(str(budget))
    if not cap.is_finite() or cap<=0 or any(not v.is_finite() or v<0 for v in values+list(wanted.values())):
        raise ValueError('gross exposure')
    used=sum(values)
    free=max(D(0),cap-used)
    scale=min(D(1),free/sum(wanted.values())) if sum(wanted.values()) else D(1)
    return dict(used=used,over=max(D(0),used-cap),free=free,
                reservations={k:(v*scale).quantize(D('.01'),rounding='ROUND_DOWN') for k,v in wanted.items()})
