"""Offline and pre-maintenance checks. No writable handle to the live ledger."""
import json,os,tempfile,time
from pathlib import Path
from contextlib import closing
from legacy_recovery import STORE,read_only,catchup,verify,valid,require,unpack
from service import Ledger

def audit(root,folder,now):
    refs=[]
    for name in ('status.json','comparison-v1.json','maker-volume-v3/status.json'):
        refs.append(json.loads((root/name).read_text()))
    a,c,h=refs
    targets=sorted({a['asof'],c['observed'],h['asof']})
    require(now-180<=targets[0]<=targets[-1]<=now+2)
    copies=[]
    for name in ('current.bin','previous.bin'):
        state=unpack((folder/name).read_bytes(),folder)
        t=state[0].asof
        valid(state,t)
        copies.append(t)
    require(now-240<=copies[1]<=copies[0]<=now+2)
    require(copies[1]<=targets[0])
    with closing(read_only(root/'ledger.sqlite')) as db, tempfile.TemporaryDirectory() as tmp:
        db.execute('pragma query_only=ON')
        db.execute('begin')
        try:
            ledger=object.__new__(Ledger)
            ledger.db=db
            ledger.restore()
            end=ledger.arena.ts
            require(end>=max(targets[-1],copies[0]))
            require([b.id for b in ledger.arena.bots]==['S1','S2','S3'])
        finally:
            db.rollback()
        state[-1].path=Path(tmp)/'comparison-v1.json'
        for t in targets:
            catchup(state,db,t)
            verify(state,refs,t)
        catchup(state,db,end)
        valid(state,end)
        return dict(checkpoints=copies,matched=targets,verifiedThrough=end,arena=3)

if __name__=='__main__':
    os.nice(16)
    print(json.dumps(audit(Path('/data/scalper-v1'),STORE,int(time.time()))))
