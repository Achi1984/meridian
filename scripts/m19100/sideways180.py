"""M19.180 sideways long candidate. Closed UTC days only, no live feeds."""
from fractions import Fraction
from hashlib import sha256
import json
import math
from pathlib import Path

from daily175 import trade
from history import guard
from short125 import NAMES, START, END, STEP, DAY, DIGEST
from switch130 import BEGIN


def select(closes, i):
    """For decision i use close i-1 against i-21 through i-2.

    Compare squared negative z scores as exact ratios. A flat window
    has no defined z score and is omitted. Ties use alphabetic order.
    """
    if type(i) is not int or i<21:
        raise ValueError('history')
    scores = {}
    for symbol in sorted(closes):
        values = closes[symbol][i-21:i]
        if len(values)!=21 or any(type(v) not in (int,float) or not 0<v<math.inf for v in values):
            raise ValueError('invalid closing price or history')
        *prior,close = map(lambda x:Fraction(str(x)),values)
        mean = sum(prior)/20
        if close>=mean:
            continue
        variance = sum((x-mean)**2 for x in prior)/20
        if variance and (mean-close)**2 > 4*variance:
            scores[symbol] = (mean-close)**2/variance
    return max(scores,key=scores.get,default=None)


def decision(closes,t,phase):
    guard(t+DAY+STEP)
    if t%DAY or t<BEGIN or t+DAY+STEP>=END:
        raise ValueError('decision bounds')
    label = phase.get(t)
    if label not in ('bear','bull','sideways'):
        raise ValueError('unknown phase')
    return select(closes,(t-START)//DAY) if label=='sideways' else None


def signals(root,phase):
    guard(END)
    digest = sha256()
    grid = list(range(START,END,STEP))
    markets,closes = {},{}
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
        closes[symbol] = [b['close'] for b in bars[95::96]]
        del raw,data,bars
    if digest.hexdigest()!=DIGEST:
        raise ValueError('frozen archive mismatch')
    longs = []
    for t in range(BEGIN,END-DAY-STEP,DAY):
        winner = decision(closes,t,phase)
        if winner:
            longs.append(trade(winner,t,1,*markets[winner]))
    return longs
