"""One confirmed 15-minute candle in, at most one research event out. UTC seconds."""
from collections import deque
from math import isfinite
from statistics import median

DAY=86400
STEP=900


class Detector:
    def __init__(self,start):
        if start%DAY:
            raise ValueError('UTC day required')
        self.start=start
        self.days=deque(maxlen=20)
        self.bars=deque(maxlen=97)
        self.regime=0
        self.last_day=None
        self.last_close=None
        self.free=start

    def btc(self,t,price):
        if (t%DAY or not isfinite(price) or price<=0 or
            (self.last_day is not None and t!=self.last_day+DAY)):
            raise ValueError('bad or missing BTC day')
        if len(self.days)==20:
            if price>max(self.days):
                self.regime=1
            elif price<min(self.days):
                self.regime=-1
        self.days.append(price)
        self.last_day=t
        return self.regime

    def close(self,t,o,h,l,c,v,received):
        if (t%STEP or received<t or received>=t+60 or
            not all(map(isfinite,(o,h,l,c,v,received))) or
            not 0<l<=min(o,c)<=max(o,c)<=h or v<0 or
            (self.last_close is not None and t!=self.last_close+STEP)):
            raise ValueError('invalid, stale, duplicate or missing close')
        if t>=self.start and (len(self.days)<20 or self.last_day!=((t-1)//DAY)*DAY or len(self.bars)<96):
            raise ValueError('missing or premature data')
        self.last_close=t
        self.bars.append((o,h,l,c,v))
        if t<self.start or t<self.free or h<1.02*self.bars[-4][0] or c>=o or c>.995*h:
            return None
        values=[x[-1] for x in self.bars]
        if min(values)<=0 or v<1.5*median(values[:-1]):
            return None
        self.free=t+8*STEP
        return {'time':t,'state':self.regime,'eligible':self.regime==1,'model_time':t+60}


def consume(start,lines):
    """JSON lines of confirmed events only. No account or network adapter."""
    import json
    feed=Detector(start)
    for line in lines:
        message=json.loads(line)
        kind=message.pop('kind')
        if kind=='btc':
            feed.btc(**message)
        elif kind=='close':
            candidate=feed.close(**message)
            if candidate is not None:
                yield json.dumps(candidate)
        else:
            raise ValueError('unsupported event')


if __name__=='__main__':
    import sys
    for item in consume(int(sys.argv[1]),sys.stdin):
        print(item,flush=True)
