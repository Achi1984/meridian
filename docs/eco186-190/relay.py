"""Synthetic-only receiver. Never creates a trading signal or takes an action."""
import sys,json,hashlib
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'end185'))
from receipt185 import Evidence,Stamp
class Relay:
    def __init__(self):
        self.trace=Evidence()
        self.ids={}
    def append(self,h,t,digest,event_id,event):
        if not isinstance(event,Stamp) or event.source not in ('archive','reader','producer','receiver'):
            raise ValueError('source')
        if type(digest)!=str or len(digest)!=64 or any(c not in '0123456789abcdef' for c in digest):
            raise ValueError('checkpoint')
        if type(event_id)!=str or not event_id.strip():raise ValueError('id')
        i=self.trace.stages.index(event.stage)
        if event.source!=('archive','reader','producer','receiver')[i]:raise ValueError('stage')
        row=(h,t,digest,event_id,event)
        if event_id in self.ids:
            if row!=self.ids[event_id]:raise ValueError('id conflict')
            return False
        if event.version!=digest or not self.trace.append(h,t,event):raise ValueError('duplicate or revision')
        self.ids[event_id]=row
        return True
    def export(self):
        return json.dumps([[h,t,d,k,vars(s)] for h,t,d,k,s in self.ids.values()],sort_keys=True,allow_nan=False).encode()
    @classmethod
    def replay(cls,blob,trusted_pin):
        if hashlib.sha256(blob).hexdigest()!=trusted_pin:raise ValueError('wrong snapshot')
        obj=cls()
        for h,t,d,k,s in json.loads(blob):
            if not obj.append(h,t,d,k,Stamp(**s)):raise ValueError('duplicate in journal')
        if obj.export()!=blob:raise ValueError('format')
        return obj
