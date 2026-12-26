"""M19.176–180. UTC prior-day indicators, using the archived OKX volume field.

Ratios compare each symbol to its own history, hence invariant under a
constant conversion from contract counts to underlying base-asset units.
"""
from pathlib import Path
import json
import math
from statistics import median, pstdev

from history import guard
from short125 import NAMES, START, DAY, END, STEP
from switch130 import BEGIN


def _read(root,symbol):
    guard(END)
    folder='m193' if symbol in ('ETH','ALGO') else 'm195transfer'
    bars=json.loads((Path(root)/folder/f'{symbol}.json').read_bytes())['bars']
    if (len(bars)!=(END-START)//STEP or
        any(x['time']!=START+i*STEP for i,x in enumerate(bars))):
        raise ValueError('invalid OKX grid')
    daily={}
    for i in range(0,len(bars),96):
        close=bars[i+95]['close']
        amounts=[x['volume'] for x in bars[i:i+96]]
        if not 0<close<math.inf or any(not 0<=v<math.inf for v in amounts):
            raise ValueError('invalid OKX close or volume')
        daily[START+i*STEP]=(close,math.fsum(amounts))
    return daily


def _day(t,panels):
    guard(t)
    if type(t) is not int or t%DAY or not BEGIN<=t<END:
        raise ValueError('UTC day')
    returns,ratios,sigma=[],[],{}
    for symbol in (*NAMES,'ALGO'):
        rows=[panels[symbol][ts] for ts in range(t-21*DAY,t,DAY)]
        sigma[symbol]=pstdev(math.log(b[0]/a[0]) for a,b in zip(rows,rows[1:]))
        if symbol in NAMES:
            returns.append(rows[-1][0]/rows[-8][0]-1)
            reference=median(row[1] for row in rows[:-1])
            if not reference>0:
                raise ValueError('zero volume reference')
            ratios.append(rows[-1][1]/reference)
    return dict(returns=returns,ratios=ratios,b=sum(x>0 for x in returns)>=3,
                v=math.fsum(ratios)/5>1,sigma=sigma)


def features(root=Path('/tmp')):
    panels={s:_read(root,s) for s in (*NAMES,'ALGO')}
    return {t:_day(t,panels) for t in range(BEGIN,END,DAY)}
