"""One-way paper recovery. Never initialize a new account during boot."""
import json,sqlite3,time,zlib,logging,fcntl
from pathlib import Path
from contextlib import closing
from legacy_state import (require,valid,unpack,persist,START,Forward,PairedMaker,
                          Sentinel,VolumeMaker)
from runner import save

STORE=Path('/data/legacy-protect-20261220')

def read_only(path):
    return sqlite3.connect(path.resolve().as_uri()+'?mode=ro',uri=True,timeout=4)

def load(folder):
    for name in ('current.bin','previous.bin'):
        try:
            state=unpack((folder/name).read_bytes(),folder)
            valid(state,state[0].asof)
            return state
        except FileNotFoundError:
            continue
        except Exception:
            logging.exception('invalid legacy checkpoint %s',name)
    raise ValueError('no verified legacy checkpoint')

def advance(state,t,raw):
    group=json.loads(raw)
    require(group and all(e['ts']==t for e in group))
    require(t>(state[0].asof or START-1))
    for obj in state:
        obj.observe(group)
    valid(state,t)

def verify(state,refs,t):
    m,s,v,f=state
    a,c,h=refs
    if t==a['asof']:
        require(json.loads(json.dumps(m.summary()))==a['maker'] and json.loads(json.dumps(s.summary()))==a['sentinel'])
    if t==c['observed']:
        require(f.summary()==c)
    if t==h['asof']:
        require(json.loads(json.dumps(v.summary()))=={k:w for k,w in h.items() if k not in ('reportedAt','historicalThrough','tapeLagSeconds')})

def bootstrap(folder):
    """Run separately with live feed untouched before switching the entrypoint."""
    with closing(read_only(folder/'history.sqlite')) as tape:
        r={n:json.loads(d) for n,d in tape.execute('select * from refs')}
        refs=[r[k] for k in ('status.json','comparison-v1.json','maker-volume-v3/status.json')]
        targets={refs[0]['asof'],refs[1]['observed'],refs[2]['asof']}
        state=[PairedMaker(),Sentinel(),VolumeMaker(),Forward(folder)]
        last=START-1
        while True:
            row=tape.execute('select t,raw from tape where t>? order by t limit 1',(last,)).fetchone()
            if not row:
                break
            for t,raw in json.loads(zlib.decompress(row[1])):
                require(last!=START-1 or t==START)
                advance(state,t,raw)
                if t in targets:
                    verify(state,refs,t)
                    targets.remove(t)
                last=t
            require(last==row[0])
            time.sleep(.04)
        require(not targets)
        persist(folder,state,last)
        return state

def catchup(state,db,end):
    t=state[0].asof
    require(end>=t and db.execute('select 1 from ticks where ts=?',(t,)).fetchone())
    while t<end:
        rows=db.execute('select ts,batch from ticks where ts>? and ts<=? order by ts limit 120',(t,end)).fetchall()
        require(rows)
        for u,raw in rows:
            require(u==t+1 or db.execute('select 1 from gaps where ts=? and missed=?',(u,u-t-1)).fetchone())
            advance(state,u,raw)
            t=u

def exclusive(folder):
    lock=(folder/'state.lock').open('a')
    try:
        fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
    except BaseException:
        lock.close()
        raise
    return lock

def warm(folder=STORE,source=Path('/data/scalper-v1/ledger.sqlite')):
    with exclusive(folder),closing(read_only(source)) as db:
        state=load(folder) if any((folder/n).exists() for n in ('current.bin','previous.bin')) else bootstrap(folder)
        while True:
            end=db.execute('select max(ts) from ticks').fetchone()[0]
            catchup(state,db,end)
            persist(folder,state,end)
            print('legacy saved',end,flush=True)
            time.sleep(60)

class Protected:
    def __init__(self,db,folder=STORE):
        self.guard=exclusive(folder)
        self.folder=folder
        self.state=load(folder)
        catchup(self.state,db.db,db.arena.ts)
        persist(folder,self.state,db.arena.ts)
        db.maker,db.sentinel,self.v,self.f=self.state
        self.f.path=db.path/'comparison-v1.json'
        self.out=db.path/'maker-volume-v3'/'status.json'
        self.historical=json.loads(self.out.read_text())['historicalThrough']
        self.saved=db.arena.ts
        self.failed=False

    def observe(self,group):
        self.f.observe(group)
        if self.failed:
            return
        try:
            self.v.observe(group)
            t=group[0]['ts']
            valid(self.state,t)
        except Exception:
            logging.exception('legacy recovery paused')
            self.failed=True
            return
        if t-self.saved>=60:
            try:
                persist(self.folder,self.state,t)
                row=self.v.summary()
                row.update(mode='paper',historicalThrough=self.historical,reportedAt=int(time.time()),tapeLagSeconds=max(0,int(time.time())-t))
                save(self.out,row)
                self.saved=t
            except Exception:
                logging.exception('legacy persistence failed')
                self.saved=t

    def publish(self):
        self.f.publish()

if __name__=='__main__':
    import os
    require(os.getuid()==10001)
    os.umask(0o077)
    os.nice(16)
    warm()
