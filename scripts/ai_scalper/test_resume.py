import os, signal, sqlite3, subprocess, sys, tempfile, time, unittest
from pathlib import Path
from test_compare import tick, batch, vol, trade, market
import compare as c

class Recovery(unittest.TestCase):
    def test_isolated_restart(self):
        with tempfile.TemporaryDirectory() as td:
            d = Path(td)
            for name in ('compare.py','resume.py'):
                (d/name).write_text(Path(__file__).with_name(name).read_text().replace('/data/scalper-v1/ledger.sqlite','test.db').replace('time.time()-s','1797800472-s'))
            def run():
                return subprocess.run([sys.executable,'-B','resume.py'],cwd=d,env=dict(os.environ,PYTHONPATH=str(Path(__file__).resolve().parent)),capture_output=True,text=True,timeout=10)
            def write(name,obj):
                (d/(name+'.json')).write_text(c.encode(obj))
            write('start',dict(after=1797800166,initial=1000,levels=c.levels,mode='paper'))
            self.assertNotEqual(run().returncode,0)
            a=c.Race()
            for i in range(1,304):
                t=1797800166+i
                g=vol(batch(t),1) if i<=300 else market(t) if i<=302 else trade(a.base,qty=2,ts=t)
                for e in g: e["funding_ts"]=1797810000
                a.step(t,tick(g))
            self.assertTrue(a.base.depth_test.pos)
            write('checkpoint',a)
            write('status',a.report())
            db=sqlite3.connect(d/'test.db')
            db.execute('create table ticks(ts integer primary key,batch text)')
            db.execute('insert into ticks values(?,?)',(t+2,'[]'))
            db.commit()
            self.assertNotEqual(run().returncode,0)
            db.execute('delete from ticks')
            g=tick(market(t+1,shift=1.4))
            for e in g: e["funding_ts"]=1797810000
            db.executemany('insert into ticks values(?,?)',[(t,'[]'),(t+1,c.encode(g))])
            db.commit()
            db.close()
            before=(d/'test.db').read_bytes()
            a.step(t+1,g)
            p=run()
            self.assertIn('resumed',p.stdout,p.stderr)
            try:
                for i in range(60):
                    if c.json.loads((d/'status.json').read_text())['asof']==t+1:
                        break
                    time.sleep(.05)
                self.assertEqual(c.json.loads((d/'checkpoint.json').read_text()),c.json.loads(c.encode(a)))
                self.assertIn('running',run().stdout)
                self.assertEqual(before,(d/'test.db').read_bytes())
            finally:
                os.kill(int(p.stdout.split()[-1]),signal.SIGTERM)
