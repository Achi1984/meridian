"""Exploratory #2687, fixed daily reversal, equal entry notionals."""
import json
import math
from history import guard, M

DAY = 1440*M
STEP = 15*M


def leg(bars,rates,i,j,side,bp):
    buy,sell = bars[i],bars[j]
    if min(buy['volume'],sell['volume'],buy['open'],sell['open'])<=0:
        raise ValueError('unpriced pair')
    carry = math.fsum(b['open']*rates[b['time']] for b in bars[i+1:j+1] if b['time']%(480*M)==0)
    return (side*(sell['open']-buy['open']-carry)
            -(sell['open']+buy['open'])*bp/10000)/buy['open']


def rank(panels,i):
    if i<96 or i%96:
        raise ValueError('UTC day required')
    scores = {k:b[i-1]['close']/b[i-96]['open']-1 for k,b in panels.items()}
    ordered = sorted(scores,key=lambda k:(scores[k],k))
    return ordered[0],ordered[-1]


def pairs(root,peers,start,end):
    guard(end)
    bars,rates = {},{}
    for k in peers:
        d = json.loads((root/('m193' if k=='ETH' else 'm195transfer')/(k+'.json')).read_bytes())
        bars[k] = d['bars']
        rates[k] = {int(t):v for t,v in d['rates'].items()}
        if ([b['time'] for b in bars[k]]!=list(range(start,end,STEP))
            or sorted(rates[k])!=list(range(start,end,480*M))):
            raise ValueError('pair data grid')
    out = []
    for t in range(start+DAY,end,DAY):
        i = (t-start)//STEP
        a,b = rank(bars,i)
        j = min(i+97,(end-start)//STEP-1)
        returns = [.5*(leg(bars[a],rates[a],i+1,j,1,bp)+leg(bars[b],rates[b],i+1,j,-1,bp))
                   for bp in (7,14)]
        out.append((t+STEP,start+j*STEP,*returns))
    return out
