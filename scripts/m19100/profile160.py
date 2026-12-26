"""M19.160. Fixed-grid OHLCV profile proxy from completed OKX 15m candles."""
import math
from history import guard, M

BINS = 24


def _check(bars,n,fields):
    guard()
    if len(bars)!=n:
        raise ValueError('bar count')
    for b in bars:
        if 'time' in b:
            guard(b['time']+15*M)
        if any(isinstance(b[k],bool) or not math.isfinite(b[k]) for k in fields):
            raise ValueError('nonfinite field')
        if b['low']>b['high']:
            raise ValueError('inverted range')
    return min(b['low'] for b in bars),max(b['high'] for b in bars)


def shape(bars):
    low,high = _check(bars,16,('low','high','open','close'))
    start,end = bars[0]['open'],bars[7]['close']
    impulse,mid = end-start,(end+start)/2
    tail = bars[8:]
    floor,ceiling = min(b['low'] for b in tail),max(b['high'] for b in tail)
    if abs(impulse)>ceiling-floor:
        if impulse>0 and floor>mid:
            return 'P'
        if impulse<0 and ceiling<mid:
            return 'b'
    return 'D' if abs(bars[-1]['close']-start)<=.25*(high-low) else 'neutral'


def area(weights):
    guard()
    if not len(weights) or any(isinstance(w,bool) or not math.isfinite(w) or w<0 for w in weights):
        raise ValueError('invalid profile')
    total = math.fsum(weights)
    if total<=0:
        raise ValueError('no volume')
    poc = lo = hi = max(range(len(weights)),key=weights.__getitem__)
    while math.fsum(weights[lo:hi+1]) < .7*total:
        if lo>0 and (hi+1==len(weights) or weights[lo-1]>=weights[hi+1]):
            lo-=1
        else:
            hi+=1
    return poc,lo,hi


def profile(bars,typical=False):
    low,high = _check(bars,96,('low','high','close','volume'))
    if high<=low:
        raise ValueError('zero price range')
    width=(high-low)/BINS
    def index(p):
        return min(BINS-1,max(0,math.floor((p-low)/width)))
    weights=[0.]*BINS
    for b in bars:
        if b['volume']<0:
            raise ValueError('negative volume')
        if typical:
            i=j=index((b['high']+b['low']+b['close'])/3)
        else:
            i,j=index(b['low']),index(b['high'])
        contribution=b['volume']/(j-i+1)
        for k in range(i,j+1):
            weights[k]+=contribution
    poc,lo,hi=area(weights)
    return low+(poc+.5)*width,low+lo*width,low+(hi+1)*width,weights
