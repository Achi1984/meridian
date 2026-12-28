"""Synthetic event contract. No IO, clock, signal computation, or orders."""
from dataclasses import dataclass
@dataclass(frozen=True)
class Stamp:
    stage:str
    time:int
    error:int
    source:str
    version:str
class Evidence:
    stages=('inputs_final','inputs_received','signal_created','signal_received')
    def __init__(self):
        self.events={}
    def append(self,h,bar,x):
        if type(h)!=int or h not in (120,240) or type(bar)!=int or bar%900000 or not 1767222000000<=bar<1798758000000:
            raise ValueError('scope')
        if not isinstance(x,Stamp) or any(type(f)!=str or not f.strip() for f in (x.source,x.version)):
            raise ValueError('metadata')
        if type(x.time)!=int or type(x.error)!=int or x.error<0 or x.time-x.error<bar or x.time+x.error>=1798758000000:
            raise ValueError('time')
        arr=self.events.get((h,bar),())
        k=self.stages.index(x.stage)
        if k<len(arr) and arr[k]==x:return False
        if k!=len(arr) or k and (x.version!=arr[0].version or x.time-x.error<arr[-1].time+arr[-1].error):
            raise ValueError('conflict, revision or uncertain sequence')
        self.events[h,bar]=arr+(x,)
        return True
    def lag(self,h,bar):
        arr=self.events.get((h,bar),())
        if len(arr)!=4:return None
        x=arr[-1]
        return x.time-x.error-bar,x.time+x.error-bar
