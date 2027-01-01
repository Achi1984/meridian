"""Offline risk limits. The order-state guard has no broker or order method."""
import math
from dataclasses import dataclass,field
from datetime import timedelta,timezone
import numpy as np

def corr(daily,a,b,day):
    if a==b: return 1.
    try:
        p=np.array([[daily[c,day-timedelta(days=i)] for i in range(31,0,-1)] for c in (a,b)])
    except KeyError:
        return None
    if not np.isfinite(p).all() or p.min()<=0: return None
    r=p[:,1:]/p[:,:-1]-1
    if np.min(r.std(axis=1))<1e-12: return None
    return float(np.corrcoef(r)[0,1])

def size(equity,peak,used,margin,stop,fee,factor):
    if not all(math.isfinite(x) for x in (equity,peak,used,margin,stop,fee,factor)):
        return 0.
    if min(equity,peak,stop,factor)<=0 or min(used,margin,fee)<0 or factor>1: return 0.
    if equity<=peak*.85: return 0.
    scale=.25 if equity<=.90*peak else .5 if equity<=.95*peak else 1.
    risk_per_unit=stop+fee*(2+stop)
    budget=min(.005*scale*equity,.015*equity-used)
    return max(0.,min(100.,budget/risk_per_unit,(equity-margin)/(.5+2*fee))*factor)

def breach(eq,peak,opening,exposure):
    """0 = continue, 1 = daily, 2 = permanent, 3 = maintenance breach."""
    return np.where(eq<=.05*exposure,3,np.where(eq<=.85*peak,2,np.where(eq<=.97*opening,1,0)))

@dataclass
class Guard:
    halted: bool=False
    orders: dict=field(default_factory=dict)

    def reserve(self,key,quantity,now,stamp,stop,kill=False):
        if kill: self.halted=True
        if self.halted: return 'halt'
        if not key or key in self.orders: return 'duplicate'
        if now.tzinfo!=timezone.utc or stamp.tzinfo!=timezone.utc: return 'time'
        if not 0<=(now-stamp).total_seconds()<60: return 'stale'
        if not all(isinstance(x,(int,float)) and not isinstance(x,bool) and math.isfinite(x) and x>0
                   for x in (stop,quantity)): return 'invalid'
        self.orders[key]=dict(requested=quantity,filled=0.,protected=0.,state='reserved')
        return 'reserved'

    def timeout(self,key):
        self.orders[key]['state']='unknown'
        self.halted=True

    def fill(self,key,cumulative,protected):
        r=self.orders[key]
        if not (r['filled']<=cumulative<=r['requested'] and protected==cumulative):
            self.halted=True
            r['state']='reconcile'
            return 'reconcile'
        r.update(filled=cumulative,protected=protected,
                 state='filled' if cumulative==r['requested'] else 'partial')
        return r['state']
