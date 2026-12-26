"""Frozen completed-bar prices and separate 24h execution returns, UTC."""
from hashlib import sha256
import math
from pathlib import Path

import bridge190
import channel190
import historical185
import short195
from history import guard
from short125 import NAMES, DAY, STEP, DIGEST


def snapshots(t,bars):
    guard(t)
    if t%DAY:
        raise ValueError('UTC midnight')
    closes=tuple(bars[t-k*STEP][3] for k in (33,17,1))
    if any(not 0<x<math.inf for x in closes):
        raise ValueError('invalid close')
    return closes


def outcomes(t,opens,rates):
    entry=t+STEP
    end=entry+DAY
    guard(end)
    if t%DAY:
        raise ValueError('UTC midnight')
    x,y=opens[entry],opens[end]
    if not (0<x<math.inf and 0<y<math.inf):
        raise ValueError('invalid fill')
    carry=math.fsum(opens[u]*rates[u] for u in range(entry+STEP,end+STEP,STEP) if u in rates)
    return tuple((side*(y-x-carry)-(x+y)*bp/10000)/x
                 for side in (1,-1) for bp in (7,14))


def build(root,venue):
    guard(bridge190.END)
    if venue not in ('early','Binance','OKX'):
        raise ValueError('unknown venue')
    source=historical185 if venue=='early' else bridge190
    start,stop=source.START,source.END
    root=Path(root)
    digest=sha256()
    panel={t:({}, {}) for t in range(start+28*DAY,stop-DAY-STEP,DAY)}
    for symbol in NAMES:
        if venue=='early':
            bars,rates=channel190._early(root,symbol)
        elif venue=='Binance':
            bars,rates=short195._binance(root,symbol)
        else:
            bars,rates=channel190._okx(root,symbol,digest)
        _,_,_,opens=channel190.prepare(bars,rates,start,stop)
        for t,(prices,returns) in panel.items():
            prices[symbol]=snapshots(t,bars)
            returns[symbol]=outcomes(t,opens,rates)
            # Match pre-existing long and short settlement conventions.
            if (returns[symbol][:2]!=source.trade(symbol,t,opens,rates)[2:4]
                    or returns[symbol][2:]!=short195.trade(symbol,t,opens,rates)[2:4]):
                raise ValueError('settlement mismatch')
    if venue=='OKX' and digest.hexdigest()!=DIGEST:
        raise ValueError('OKX archive drift')
    return panel
