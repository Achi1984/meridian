"""Forward paper only. Run in a private directory with pinned modules."""
import json, os, time, sqlite3, fcntl
from collections import deque, Counter
from pathlib import Path
from maker_depth import PairedMaker
from maker_volume import VolumeDepth as V3
from arm30 import VolumeDepth as V4
from arm75 import VolumeDepth as V5

levels = dict(V2=None,V3=.50,V4=.30,V5=.75)

def restore(obj, data):
    for k,v in data.items():
        old = getattr(obj,k,None)
        if hasattr(old,'__dict__') and not isinstance(old,dict):
            restore(old,v)
        elif isinstance(old,Counter):
            old.update(v)
        elif k=='hist':
            for key,rows in v.items():
                old[key].extend(rows)
        else:
            setattr(obj,k,v)

def encode(x):
    return json.dumps(x,default=lambda v:list(v) if isinstance(v,deque) else vars(v),allow_nan=False,separators=(',',':'))

class Race:
    def __init__(self):
        self.base = PairedMaker()
        self.V3,self.V4,self.V5 = V3(),V4(),V5()
        self.missing = 0
        self.stats = {k:dict(peak=1000.,dd=0.,unmarked=0,avoided=0.,missed=0.) for k in levels}

    def arms(self):
        return dict(V2=self.base.depth_test,V3=self.V3,V4=self.V4,V5=self.V5)

    def step(self,ts,group):
        b = self.base
        if not group or any(e['ts']!=ts or not {'executionReady','bookMs','buyHigh','sellLow'}<=e.keys() for e in group):
            raise ValueError('bad tape')
        if b.asof is not None:
            self.missing += ts-b.asof-1
        orders,fills,depth = b.orders,b.filled,b.depth_test.filled
        b.observe(group)
        if b.depth_test.halted:
            raise ValueError('V2 stopped')
        events = {e['symbol']:e for e in group}
        changes = {}
        for k,a in self.arms().items():
            s = self.stats[k]
            if k!='V2':
                count = a.blocked_depth_closed
                pnl = a.blocked_depth_pnl
                a.observe(b,events,b.orders>orders,b.filled>fills,b.depth_test.filled>depth)
                if a.blocked_depth_closed>count:
                    delta = a.blocked_depth_pnl-pnl
                    s['avoided'] += max(-delta,0.)
                    s['missed'] += max(delta,0.)
                    changes[k] = dict(v2Net=delta,case=a.last_closed_block)
            if a.mark is None:
                s['unmarked'] += 1
            else:
                s['peak'] = max(s['peak'],a.mark)
                s['dd'] = max(s['dd'],1-a.mark/s['peak'])
        return changes

    def report(self):
        b = self.base
        accounts = {}
        for k,a in self.arms().items():
            accounts[k] = dict(a.report(b),arm=k,threshold=levels[k],cash=a.cash,initial=1000,
                               spread=a.spread,slippage=a.slip,metrics=self.stats[k])
        return dict(mode='paper',start=b.start,asof=b.asof,reported=int(time.time()),
                    missing=self.missing,source=b.summary()['state'],accounts=accounts)

def write(name,data):
    temp = Path(name+'.tmp')
    temp.write_text(encode(data)+'\n')
    temp.replace(name)

def main():
    os.umask(0o077)
    os.nice(15)
    lock = open('lock','a')
    fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
    db = sqlite3.connect('file:/data/scalper-v1/ledger.sqlite?mode=ro',uri=True,timeout=4)
    db.execute('pragma query_only=ON')
    race = Race()
    state = Path('checkpoint.json')
    if state.exists():
        restore(race,json.loads(state.read_text()))
        cursor = race.base.asof
        if db.execute('select min(ts) from ticks').fetchone()[0]>cursor+1:
            raise ValueError('retention gap')
    else:
        cursor = max(int(time.time()),db.execute('select max(ts) from ticks').fetchone()[0])
        with open('start.json','x') as out:
            out.write(encode(dict(after=cursor,initial=1000,levels=levels,mode='paper')))
    last = 0
    while True:
        rows = db.execute('select ts,batch from ticks where ts>? order by ts limit 30',(cursor,)).fetchall()
        for ts,raw in rows:
            changes = race.step(ts,json.loads(raw))
            cursor = ts
            if changes:
                write('case-%s.json'%ts,changes)
            if ts-last>=30 or changes:
                write('checkpoint.json',race)
                write('status.json',race.report())
                last = ts
        time.sleep(.5 if not rows else .15)

if __name__=='__main__':
    main()
