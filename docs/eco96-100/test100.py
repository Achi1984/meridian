import os,tempfile,unittest,subprocess
from dataclasses import replace
from concurrent.futures import ThreadPoolExecutor
from simulator import *
class Simulation(unittest.TestCase):
    def setUp(self):
        d=tempfile.TemporaryDirectory()
        self.addCleanup(d.cleanup)
        self.db=Path(d.name)/'offline.db'
        fresh(self.db,100000)
        self.p=fixture()
        self.e=stream(self.p)
        self.t=self.e.available_by
    def hold(self):
        stage(self.db,0,self.e,self.t+1,self.t+2,self.t+20,3,60000)
    def fill(self):
        return record(self.db,1,self.e.key,'F1',1,D(9),self.t+3)
    def state(self,rev):
        with tx(self.db) as c:
            return status(c,rev),c.execute('SELECT state FROM claims').fetchall()
    def test_receipt(self):
        self.hold()
        self.assertEqual(self.fill(),'PARTIAL')
        self.assertEqual(record(self.db,2,self.e.key,'F2',2,D('9.3'),self.t+4),'PENDING')
        self.assertEqual(confirm(self.db,3,self.e,self.t+5),D('9.2'))
        self.assertEqual(self.state(4),(40000,[('CONFIRMED',)]))
        with self.assertRaises(ValueError):confirm(self.db,4,self.e,self.t+6)
    def test_bad_stream(self):
        for bad in (replace(self.p[-1],seq=50),replace(self.p[-1],observed=self.e.end-1),
                    replace(self.p[-1],bar=replace(self.p[-1].bar,final=False))):
            with self.assertRaises(ValueError):stream(self.p[:-1]+[bad])
        with self.assertRaises(ValueError):stream(self.p[:-1])
    def test_backdate(self):
        with self.assertRaises(ValueError):stage(self.db,0,self.e,self.e.end,self.t+2,self.t+20,3,60000)
        self.hold()
        for when in (self.t,self.t+21):
            with self.assertRaises(ValueError):record(self.db,1,self.e.key,'F',3,9,when)
    def test_partial(self):
        self.hold(); self.fill()
        with self.assertRaises(ValueError):confirm(self.db,2,self.e,self.t+5)
        for ticket,n in [('F1',1),('F2',3)]:
            with self.assertRaises(ValueError):record(self.db,2,self.e.key,ticket,n,9,self.t+4)
        self.assertEqual(self.state(2),(40000,[('PARTIAL',)]))
    def test_adverse(self):
        self.hold()
        self.assertEqual(record(self.db,1,self.e.key,'F',3,20,self.t+3),'BREACH')
        with self.assertRaises(ValueError):confirm(self.db,2,self.e,self.t+4)
        with self.assertRaises(ValueError):claim(self.db,2,'OTHER','OTHER',1,1,2,3,1)
    def test_missing_db(self):
        self.db.unlink()
        with self.assertRaises(sqlite3.OperationalError):self.hold()
        self.assertFalse(self.db.exists())
    def crash(self,phase,part=False):
        code="""from simulator import *
import os
e=stream(fixture())
t=e.available_by
def stop(p):
    if p==sys.argv[2]:os._exit(73)
if sys.argv[3]=='1':record(sys.argv[1],1,e.key,'F',1,9,t+3,stop)
else:claim(sys.argv[1],0,e.key,'ALGO',60000,t+1,t+2,t+20,3,stop)
"""
        r=subprocess.run([sys.executable,'-B','-c',code,str(self.db),phase,str(int(part))],cwd=Path(__file__).parent,timeout=10)
        self.assertEqual(r.returncode,73)
    def test_crash_before(self):
        self.crash('before_commit')
        self.assertEqual(self.state(0),(100000,[]))
    def test_crash_after(self):
        self.crash('after_commit')
        self.assertEqual(self.state(1),(40000,[('HELD',)]))
        with self.assertRaises(ValueError):claim(self.db,1,'SECOND','ALGO',1,1,2,3,1)
    def test_fill_crash(self):
        self.hold();self.crash('before_commit',True)
        self.assertEqual(self.state(1),(40000,[('HELD',)]))
        self.crash('after_commit',True)
        self.assertEqual(self.state(2),(40000,[('PARTIAL',)]))
        with self.assertRaises(ValueError):record(self.db,2,self.e.key,'F',1,9,self.t+3)
    def test_restore(self):
        backup=self.db.read_bytes()
        self.hold()
        self.db.write_bytes(backup)
        with self.assertRaises(ValueError):self.state(1)
    def test_damage(self):
        self.db.write_bytes(b'broken'*500)
        with self.assertRaises(sqlite3.DatabaseError):self.state(0)
    def test_race(self):
        def attempt(i):
            try:claim(self.db,0,str(i),'T'+str(i),60000,1,2,3,1)
            except ValueError:return 0
            return 1
        with ThreadPoolExecutor(8) as pool:self.assertEqual(sum(pool.map(attempt,range(32))),1)
        self.assertEqual(self.state(1)[0],40000)
