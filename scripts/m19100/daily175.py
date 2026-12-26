"""Frozen five-market daily breakout and failed breakout. No orders."""
from fractions import Fraction
from hashlib import sha256
import json
import math
from pathlib import Path

from history import guard
from short125 import NAMES, START, END, STEP, DAY, DIGEST
from switch130 import BEGIN


def select(rows):
    """Select each side separately. Rank decimal price ratios exactly."""
    long, short = {}, {}
    for symbol in sorted(rows):
        if any(isinstance(v,bool) or not 0<v<math.inf for v in rows[symbol]):
            raise ValueError('invalid price')
        o,h,c,h20,h7 = (Fraction(str(v)) for v in rows[symbol])
        if c>h20:
            long[symbol] = c/h20
        if h>h7 and c<o and c<h7:
            short[symbol] = h/h7
    return (max(long,key=long.get,default=None),max(short,key=short.get,default=None))


def prior(days,i):
    """Days indexed from UTC 2024-01-01. Decision at start of day i."""
    if not 21<=i<=len(days):
        raise ValueError('insufficient history')
    o,h,c = days[i-1]
    return (o,h,c,max(d[1] for d in days[i-21:i-1]),
            max(d[1] for d in days[i-8:i-1]))


def trade(symbol,decision,side,prices,rates):
    t = decision+STEP
    end = t+DAY
    guard(end)
    if side not in (1,-1) or decision%DAY or decision<BEGIN or end>=END:
        raise ValueError('trade bounds')
    j = (t-START)//STEP
    x,y = prices[j],prices[j+96]
    # The signal midnight is before entry; the next midnight is still held.
    paid = math.fsum(prices[n]*rates[START+n*STEP] for n in (j+31,j+63,j+95))
    net = [(side*(y-x-paid)-(x+y)*bp/10000)/x for bp in (7,14)]
    return t,end,*net,symbol


def signals(root=Path('/tmp')):
    guard(END)
    digest = sha256()
    grid = list(range(START,END,STEP))
    markets,days = {},{}
    for symbol in NAMES:
        path = Path(root)/('m193' if symbol=='ETH' else 'm195transfer')/f'{symbol}.json'
        raw = path.read_bytes()
        digest.update(raw)
        data = json.loads(raw)
        bars = data['bars']
        rates = {int(k):v for k,v in data['rates'].items()}
        if ([b['time'] for b in bars]!=grid or sorted(rates)!=grid[::32]
                or any(not b['volume']>0 for b in bars)):
            raise ValueError('incomplete panel')
        markets[symbol] = [b['open'] for b in bars],rates
        days[symbol] = [(bars[j]['open'],max(b['high'] for b in bars[j:j+96]),
                         bars[j+95]['close']) for j in range(0,len(bars),96)]
        del raw,data,bars
    if digest.hexdigest()!=DIGEST:
        raise ValueError('frozen archive mismatch')
    longs,shorts,audit = [],[],{}
    for t in range(BEGIN,END-DAY-STEP,DAY):
        guard(t+DAY+STEP)
        i = (t-START)//DAY
        audit[t] = {s:prior(days[s],i) for s in NAMES}
        bull,bear = select(audit[t])
        if bull:
            longs.append(trade(bull,t,1,*markets[bull]))
        if bear:
            shorts.append(trade(bear,t,-1,*markets[bear]))
    return longs,shorts,audit
