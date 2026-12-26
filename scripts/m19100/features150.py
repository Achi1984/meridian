"""M19.150. Closed 30-minute windows from Binance perpetual quarter-hour bars."""
import math
from pathlib import Path
from features135 import _bars, _index, _change, PEERS, END
from history import guard


def flags(v0,b0,v1,b1,r,prev,now):
    if (len(prev)!=5 or len(now)!=5 or
        any(type(x) not in (int,float) or not math.isfinite(x)
            for x in (v0,b0,v1,b1,r,*prev,*now)) or
        not (v0>0 and v1>0 and 0<=b0<=v0 and 0<=b1<=v1)):
        raise ValueError('invalid half-hour inputs')
    old,new = b0/v0,b1/v1
    current = sum(x>0 for x in now)
    prior = sum(x>0 for x in prev)
    return r>0 and new>.5, r<0 and new<.5 and new<old, current>=3 and current>prior


def _inputs(t,tables):
    idx = _index(t)
    algo = tables['ALGO']
    def volume(start):
        v = algo['volume'][start:start+2]
        b = algo['buy'][start:start+2]
        if len(v)!=2 or len(b)!=2 or any(not 0<=x<=y<math.inf for x,y in zip(b,v)):
            raise ValueError('invalid base volume')
        if not math.fsum(v)>0:
            raise ValueError('empty half hour')
        return math.fsum(v),math.fsum(b)
    def peers(end):
        return [_change(tables[s]['close'],end-3,end-1) for s in PEERS]
    return (*volume(idx-4),*volume(idx-2),_change(algo['close'],idx-3,idx-1),
            peers(idx-2),peers(idx))


def inputs(times,root=Path('/tmp')):
    guard(END)
    tables={s:_bars(root,s) for s in ('ALGO',*PEERS)}
    return {t:_inputs(t,tables) for t in times}
