"""Prior 20-day low short in confirmed bear phase. Offline, UTC, single slot."""
from fractions import Fraction
from hashlib import sha256
import math
from pathlib import Path

import bridge190
import channel190
import historical185
from history import guard
from short125 import NAMES, DAY, STEP, DIGEST


def pick(data):
    qualified={}
    for symbol,(close,lows) in data.items():
        if len(lows)!=20 or any(isinstance(v,bool) or not 0<v<math.inf for v in (close,*lows)):
            raise ValueError('invalid channel')
        ratio=Fraction(str(close))/Fraction(str(min(lows)))
        if ratio<1:
            qualified[symbol]=ratio
    return min(qualified,key=lambda s:(qualified[s],s),default=None)


def _binance(root,s):
    bars={}
    for m in bridge190.MONTHS:
        for r in bridge190.rows(bridge190.source(root,s,m,False)[0]):
            t=int(r[0])
            guard(t+STEP)
            if int(r[6])!=t+STEP-1 or t in bars:
                raise ValueError('duplicate or malformed bar')
            bars[t]=tuple(map(float,r[1:6]))
    rates=bridge190.settlements((int(r[0]),int(r[1]),float(r[2])) for m in bridge190.MONTHS
                                for r in bridge190.rows(bridge190.source(root,s,m,True)[0]))
    return bars,rates


def prior(low,close,i):
    if not 21<=i<=len(close) or len(low)!=len(close):
        raise ValueError('signal coverage')
    return close[i-1],low[i-21:i-1]


def trade(symbol,t,prices,rates):
    entry=t+STEP
    end=entry+DAY
    guard(end)
    if t%DAY or symbol not in NAMES:
        raise ValueError('trade bounds')
    x,y=prices[entry],prices[end]
    carry=math.fsum(prices[u]*rate for u,rate in rates.items() if entry<u<=end)
    return entry,end,*[(x-y+carry-(x+y)*bp/10000)/x for bp in (7,14)],symbol


def signals(root,slow,venue):
    guard(bridge190.END)
    if venue not in ('early','Binance','OKX'):
        raise ValueError('unknown venue')
    root=Path(root)
    source=historical185 if venue=='early' else bridge190
    start,stop=source.START,source.END
    markets={}
    digest=sha256()
    for s in NAMES:
        if venue=='early':
            bars,rates=channel190._early(root,s)
        elif venue=='Binance':
            bars,rates=_binance(root,s)
        else:
            bars,rates=channel190._okx(root,s,digest)
        _,low,close,prices=channel190.prepare(bars,rates,start,stop)
        markets[s]=(low,close,prices,rates)
    if venue=='OKX' and digest.hexdigest()!=DIGEST:
        raise ValueError('OKX archive drift')
    rows,audit=[],{}
    for t in range(start+28*DAY,stop-DAY-STEP,DAY):
        if slow.get(t) not in ('bear','bull','sideways'):
            raise ValueError('missing phase')
        if slow[t]!='bear':
            continue
        i=(t-start)//DAY
        audit[t]={s:prior(*markets[s][:2],i) for s in NAMES}
        s=pick(audit[t])
        if s is not None:
            rows.append(trade(s,t,*markets[s][2:]))
    return rows,audit
