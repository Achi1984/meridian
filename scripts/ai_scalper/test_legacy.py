import os,sqlite3,tempfile,unittest,json,zlib
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch
import legacy_recovery as r
from legacy_state import pack,unpack
from test_compare import tick,market,batch,trade,vol

class Legacy(unittest.TestCase):
    def setUp(self):
        temp=tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.d=d=Path(temp.name)
        self.db=db=sqlite3.connect(d/'ledger.sqlite')
        self.addCleanup(db.close)
        db.executescript('create table ticks(ts integer primary key,batch text);create table gaps(ts integer,missed integer);')
        self.a=[r.PairedMaker(),r.Sentinel(),r.VolumeMaker(),r.Forward(d)]
        self.rows=[]
        self.t=r.START-1
        self.pub=patch.object(r.Forward,'publish',lambda x:None)
        self.pub.start()
        self.addCleanup(self.pub.stop)

    def step(self,i):
        t=r.START+i-1
        g=vol(batch(t),1) if i<=300 else market(t) if i<=302 else trade(self.a[0],qty=2,ts=t) if i==303 else market(t,shift=1.4)
        for e in g:e['funding_ts']=r.START+3000
        raw=json.dumps(tick(g))
        self.rows.append((t,raw))
        self.db.execute('insert into ticks values(?,?)',(t,raw))
        r.advance(self.a,t,raw)
        self.t=t
        return g

    def test_graph(self):
        for i in range(1,304):self.step(i)
        self.assertTrue(self.a[0].depth_test.pos)
        r.persist(self.d,self.a,self.t)
        a=r.load(self.d)
        self.assertEqual(pack(a),pack(self.a))
        self.assertIs(a[-1].candidate.arena.history,a[-1].candidate.arena.bots[0].windows)
        self.step(304)
        r.catchup(a,self.db,self.t)
        self.assertEqual(pack(a),pack(self.a))
        r.persist(self.d,a,self.t)
        (self.d/'current.bin').write_bytes(b'broken')
        with self.assertLogs(level='ERROR'):b=r.load(self.d)
        r.catchup(b,self.db,self.t)
        self.assertEqual(pack(b),pack(a))
        self.db.execute('delete from ticks')
        with self.assertRaises(ValueError):r.catchup(b,self.db,self.t)

    def test_no_reset(self):
        with self.assertRaises(ValueError):r.load(self.d)
        with r.exclusive(self.d),self.assertRaises(BlockingIOError):r.exclusive(self.d)
        self.step(1)
        b=unpack(pack(self.a),self.d)
        self.step(3)
        with self.assertRaises(ValueError):r.catchup(b,self.db,self.t)
        self.db.execute('insert into gaps values(?,1)',(self.t,))
        r.catchup(b,self.db,self.t)
        self.assertEqual(pack(b),pack(self.a))

    def test_migration(self):
        for i in range(1,15):self.step(i)
        m,s,v,f=self.a
        db=sqlite3.connect(self.d/'history.sqlite')
        db.executescript('create table refs(name text,doc text);create table tape(t integer,raw blob);')
        ref={'status.json':dict(asof=self.t,maker=m.summary(),sentinel=s.summary()),'comparison-v1.json':f.summary(),'maker-volume-v3/status.json':dict(v.summary(),historicalThrough=self.t)}
        for name,val in ref.items():
            db.execute('insert into refs values(?,?)',(name,json.dumps(val)))
            out=self.d/name
            out.parent.mkdir(exist_ok=True)
            out.write_text(json.dumps(val))
        db.execute('insert into tape values(?,?)',(self.t,zlib.compress(json.dumps(self.rows).encode())))
        db.commit()
        db.close()
        staging=self.d/'backup'
        staging.mkdir()
        (self.d/'history.sqlite').rename(staging/'history.sqlite')
        a=r.bootstrap(staging)
        self.assertEqual(pack(a),pack(self.a))
        ledger=SimpleNamespace(path=self.d,db=self.db,arena=SimpleNamespace(ts=self.t))
        p=r.Protected(ledger,staging)
        self.addCleanup(p.guard.close)
        for i in range(15,75):
            g=self.step(i)
            ledger.maker.observe(g)
            ledger.sentinel.observe(g)
            p.observe(g)
        self.assertEqual(pack(self.a),pack(r.load(staging)))

    def test_isolated_monitor(self):
        from legacy_runtime import Runtime
        x=Runtime.__new__(Runtime)
        x.process=None
        x.retry=0
        x.folder=self.d
        with patch('legacy_runtime.subprocess.Popen') as spawn:
            spawn.return_value.poll.return_value=None
            x.monitor()
            x.monitor()
            spawn.assert_called_once()
            self.assertEqual(set(spawn.call_args.kwargs['env']),{'PYTHONPATH'})
            spawn.return_value.poll.return_value=1
            x.monitor()
            spawn.assert_called_once()
            x.retry=0
            with self.assertLogs(level='ERROR'):x.monitor()
            self.assertEqual(spawn.call_count,2)

    def test_audit(self):
        from service import Ledger
        from legacy_check import audit
        root=self.d/'live'
        folder=self.d/'check'
        folder.mkdir()
        (root/'maker-volume-v3').mkdir(parents=True)
        ledger=Ledger(root,init=True)
        self.addCleanup(ledger.close)
        for i in range(1,10):
            g=self.step(i)
            ledger.tick(g)
            if i in (3,6):r.persist(folder,self.a,self.t)
        m,s,v,f=self.a
        ref={'status.json':dict(asof=self.t,maker=m.summary(),sentinel=s.summary()),'comparison-v1.json':f.summary(),'maker-volume-v3/status.json':dict(v.summary(),historicalThrough=self.t)}
        for name,val in ref.items():
            (root/name).write_text(json.dumps(val))
        before=(root/'ledger.sqlite').read_bytes()
        self.assertEqual(audit(root,folder,self.t)['verifiedThrough'],self.t)
        self.assertEqual(before,(root/'ledger.sqlite').read_bytes())
        ref['status.json']['maker']['equity']+=1
        (root/'status.json').write_text(json.dumps(ref['status.json']))
        with self.assertRaises(ValueError):audit(root,folder,self.t)

    def test_two_worker_boots(self):
        import asyncio
        import service
        from legacy_runtime import Runtime
        root=self.d/'live'
        staging=self.d/'mirror'
        staging.mkdir()
        (root/'maker-volume-v3').mkdir(parents=True)
        ledger=service.Ledger(root,init=True)
        try:
            for i in range(1,304):
                g=self.step(i)
                ledger.tick(g)
                if i==299:r.persist(staging,self.a,self.t)
            self.assertTrue(self.a[0].depth_test.pos)
            (root/'maker-volume-v3/status.json').write_text(json.dumps({'historicalThrough':self.t}))
        finally:
            ledger.close()
        for start,end in ((304,310),(310,375)):
            ledger=service.Ledger(root)
            try:
                with patch('legacy_runtime.subprocess.Popen') as spawn:
                    spawn.return_value.poll.return_value=None
                    obs=Runtime(ledger,staging)
                    self.assertEqual(pack(obs.state),pack(self.a))
                    async def stream():
                        for i in range(start,end):
                            yield self.step(i)
                    with patch.object(service,'batches',stream):
                        asyncio.run(service.serve(ledger,limit=end-start,observer=obs))
                    self.assertEqual(pack(obs.state),pack(self.a))
                    spawn.assert_called_once()
                    self.assertFalse(obs.failed)
                    self.assertEqual(ledger.arena.ts,self.t)
                    self.assertEqual(json.loads((root/'status.json').read_text())['maker'],self.a[0].summary())
            finally:
                ledger.close()
        saved=json.loads((root/'maker-volume-v3/status.json').read_text())
        self.assertEqual(saved['start'],r.START)
        self.assertEqual(saved['historicalThrough'],r.START+302)
        self.assertGreater(saved['asof'],saved['historicalThrough'])
