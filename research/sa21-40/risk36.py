"""SA36–38. Offline example for spot longs in whole units. No trading interface."""
from decimal import Decimal as D
from datetime import timezone
from math import floor


def sizing(equity, day_open, peak, entry, stop, cost, occupied=False):
    if any(type(x) not in (int,float,D) for x in (equity,day_open,peak,entry,stop,cost)):
        raise ValueError('numeric inputs')
    e,d,p,a,s,c = [D(str(x)) for x in (equity,day_open,peak,entry,stop,cost)]
    if not all(x.is_finite() for x in (e,d,p,a,s,c)) or not (
            0<e<=p and 0<d<=p and 0<s<a and c>=0 and type(occupied) is bool):
        raise ValueError('invalid inputs')
    if occupied or e<=D('.99')*d or e<=D('.9')*p:
        return 0
    return floor(min(D('.005')*e/(a-s+c),D('.30')*e/a))


class Gate:
    """Any order for risk reduction stays outside the entry gate."""
    def __init__(self):
        self.last=None
        self.day=None
        self.peak=0
        self.halt=False
        self.blocked=False
        self.seen=set()

    def observe(self,ts,equity):
        if ts.utcoffset() is None or (self.last and ts<=self.last):
            raise ValueError('timestamp')
        t=ts.astimezone(timezone.utc)
        e=D(str(equity))
        if not e.is_finite() or e<=0:
            raise ValueError('equity')
        if self.day!=t.date():
            if t.time().isoformat()!='00:00:00':
                raise ValueError('UTC baseline missing')
            self.day,self.open,self.blocked=t.date(),e,False
        self.last,self.equity=t,e
        self.peak=max(self.peak,e)
        self.halt |= e<=D('.90')*self.peak
        self.blocked |= e<=D('.99')*self.open

    def request(self,signal,entry,stop,cost,occupied):
        if not self.last or not signal or signal in self.seen or self.halt or self.blocked:
            return 0
        n=sizing(self.equity,self.open,self.peak,entry,stop,cost,occupied)
        self.seen.add(signal)
        return n
