"""ECO149. Offline snapshot comparison against an independently retained event list."""
import sys,tempfile,unittest
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
from dataclasses import replace
sys.path.append(str(Path(__file__).resolve().parents[1]/'eco141-145'))
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'end145'))
from budget import Pool,Request,need
T=1798449300000
R=Request('a','1','ALGO',T,1,10,100,5,1)
L=(3000,1500,1800,100,{'ALGO':'crypto','WLD':'crypto'})
def reconcile(pool,limits,archive):
    ref=Pool(':memory:',*limits)
    try:
        for args,kwargs in archive:ref.apply(*args,**kwargs)
        with pool.db:
            pool.db.execute('BEGIN')
            for table in ('limits145','orders145','charges145','messages145'):
                sql='SELECT * FROM '+table+' ORDER BY id'
                need(pool.db.execute(sql).fetchall()==ref.db.execute(sql).fetchall(),table)
            return True
    finally:ref.close()
class Stress(unittest.TestCase):
    def setUp(self):
        d=tempfile.TemporaryDirectory()
        self.addCleanup(d.cleanup)
        self.path=d.name+'/risk.db'
        self.p=Pool(self.path,*L)
        self.addCleanup(self.p.close)
        self.events=[]
    def record(self,*args,**kw):
        kw.setdefault('ts',T)
        if self.p.apply(*args,**kw):self.events.append((args,kw))
    def start(self):
        self.record('1','a','reserve',request=R)
        self.record('2','a','entry_fill',10,fee=10)
    def test_race(self):
        def attempt(i):
            p=Pool(self.path,*L)
            try:
                x=replace(R,token=str(i),account=str(i),event=T-i)
                return p.apply(str(i),str(i),'reserve',request=x,ts=T)
            except ValueError as ex:
                if str(ex) not in ('pool','concentration','daily risk'):raise
                return False
            finally:p.close()
        with ThreadPoolExecutor(8) as ex:self.assertEqual(sum(ex.map(attempt,range(16))),1)
        self.assertEqual(self.p.state()['remaining'],30)
    def test_shock(self):
        self.start()
        self.record('3','a','funding',funding=1000)
        with self.assertRaisesRegex(ValueError,'daily risk'):
            self.record('4','b','reserve',request=replace(R,token='b',lots=1,coin='WLD'))
        self.record('5','a','exit_request',10)
        self.record('6','a','exit_fill',10,cycle='5',gross=-5000,fee=100)
        self.assertEqual(self.p.state()['remaining'],-6010)
        self.assertTrue(reconcile(self.p,L,self.events))
    def test_missing_charge(self):
        self.start()
        with self.p.db:self.p.db.execute("DELETE FROM charges145 WHERE id='2'")
        self.assertEqual(self.p.state()['used'],0)
        with self.assertRaisesRegex(ValueError,'charges145'):reconcile(self.p,L,self.events)
    def test_missing_ticket(self):
        self.start()
        with self.p.db:self.p.db.execute('DELETE FROM orders145')
        self.assertEqual(self.p.state()['risk'],0)
        with self.assertRaisesRegex(ValueError,'orders145'):reconcile(self.p,L,self.events)
    def test_collision(self):
        self.start()
        with self.assertRaisesRegex(ValueError,'message collision'):self.record('2','a','entry_fill',10,fee=0)
        self.assertTrue(reconcile(self.p,L,self.events))
    def test_late_fill(self):
        self.record('1','a','reserve',request=R)
        self.record('2','a','cancel_request')
        self.record('3','a','entry_fill',8,fee=80)
        with self.assertRaises(ValueError):self.record('4','a','cancel_ack',0)
        self.record('5','a','cancel_ack',8)
        self.assertEqual(self.p.state()['remaining'],-28)
        self.assertTrue(reconcile(self.p,L,self.events))
if __name__=='__main__':unittest.main()
