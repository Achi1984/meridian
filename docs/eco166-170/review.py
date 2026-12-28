"""ECO169 independent characterization of ECO163. Synthetic only.
Known limitations are asserted as observations of the old version.
"""
import json,sqlite3,sys,unittest
from contextlib import closing
from pathlib import Path
from tempfile import TemporaryDirectory
from concurrent.futures import ThreadPoolExecutor
root=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(root/k) for k in ('end165','eco161-165')]
from shared import initialize,transact
T=1797979500000 # 23:45 Europe/Vienna
MID=T+900000
CAP=(3000,1500,1800,100,{'ALGO':'basket','ICP':'basket'})

def reserve(k='x',acct='alpha',coin='ALGO',ts=T,size=10,side=1,event=None):
    req=dict(token=k,account=acct,coin=coin,event=ts if event is None else event,
             side=side,lots=size,unit=100,loss=5,fee=1)
    return dict(token=k,message='r'+k,action='reserve',request=req,ts=ts)

class Baseline(unittest.TestCase):
    def setUp(self):
        self.home=TemporaryDirectory()
        self.addCleanup(self.home.cleanup)
        self.path=Path(self.home.name)/'synthetic.db'
        self.pin=initialize(self.path,CAP,['alpha','beta'])
    def send(self,e,m=None):
        self.pin=transact(self.path,self.pin,e,{} if m is None else m,10)
    def event(self,key,action,t,qty=0,**kw):
        self.send(dict(token='x',message=key,action=action,ts=t,qty=qty,**kw))
    def fill(self):
        self.send(reserve())
        self.event('e','entry_fill',T+3,10,fee=10)
    def book(self):
        with closing(sqlite3.connect(self.path)) as db:
            return json.loads(db.execute('select body from simulation').fetchone()[0])['events']
    def test_exact_replay_and_conflicting_replay(self):
        self.send(reserve())
        pin=self.pin
        self.send(reserve())
        self.assertEqual(self.pin,pin)
        with self.assertRaisesRegex(ValueError,'collision'):self.send(reserve(size=9))
        self.assertEqual(self.book(),[reserve()])
    def test_cross_account_and_opposite_exposure(self):
        self.send(reserve())
        with self.assertRaisesRegex(ValueError,'shared signal'):self.send(reserve('y','beta',size=1))
        with self.assertRaisesRegex(ValueError,'unknown account'):self.send(reserve('z','other',size=1))
        self.send(reserve('v','beta',side=-1,size=4))
        with self.assertRaisesRegex(ValueError,'pool'):self.send(reserve('w','alpha','ICP',size=1))
        self.assertEqual(len(self.book()),2)
    def test_race_and_pin(self):
        def attempt(k):
            try:return transact(self.path,self.pin,reserve(k,k,size=3),{},10)
            except ValueError as exc:
                self.assertIn('stale pin',str(exc))
        with ThreadPoolExecutor(2) as workers:
            pins=list(workers.map(attempt,['alpha','beta']))
        self.assertEqual(len([s for s in pins if s]),1)
        self.assertEqual(len(self.book()),1)
    def test_modified_snapshot(self):
        self.fill()
        with closing(sqlite3.connect(self.path)) as db,db:
            db.execute("update simulation set body='{}'")
        with self.assertRaisesRegex(ValueError,'modified'):self.send(reserve('y','beta','ICP',T+4,1))
    def test_missing_stale_future_mark_and_open_loss(self):
        self.fill()
        # daily headroom = 100 - 10 paid - 60 reserved = 30
        # fresh 93 consumes 20 extra; a 2-lot candidate needs 14
        r=reserve('y','beta','ICP',T+20,2)
        for m in ({},{'x':(T+9,100)},{'x':(T+21,101)},{'x':(T+19,93)}):
            with self.assertRaisesRegex(ValueError,'marks'):self.send(r,m)
        self.assertEqual(len(self.book()),2)
        self.send(r,{'x':(T+10,94)})
    def test_late_partial_and_exit_only_release(self):
        self.send(reserve())
        self.event('f1','entry_fill',T+1,4,fee=4)
        self.event('cancel','cancel_request',T+2)
        self.event('late','entry_fill',T+3,2,fee=2)
        with self.assertRaises(ValueError):self.event('stale','cancel_ack',T+4,4)
        r=reserve('y','beta','ICP',T+5,8)
        with self.assertRaises(ValueError):self.send(r,{'x':(T+5,100)})
        self.event('ack','cancel_ack',T+6,6)
        self.event('exit','exit_request',T+7,6)
        with self.assertRaises(ValueError):self.event('wrong','exit_fill',T+8,6,cycle='other',fee=6,gross=0)
        self.event('done','exit_fill',T+9,6,cycle='exit',fee=6,gross=0)
        self.send(reserve('y','beta','ICP',T+10,10))
    def test_exit_allowed_after_shock(self):
        self.fill()
        self.event('fund','funding',T+4,funding=110)
        self.event('exit','exit_request',T+5,10)
        self.event('sold','exit_fill',T+6,10,cycle='exit',fee=10,gross=-50)
        with self.assertRaisesRegex(ValueError,'daily risk'):self.send(reserve('y','beta','ICP',T+7,1))
    def test_gap_prefill_mark_accepted(self):
        self.fill()
        self.send(reserve('y','beta','ICP',T+4,1),{'x':(T+1,100)})
        self.assertEqual(len(self.book()),3,'old implementation accepted pre-fill mark')
    def test_gap_day_roll_blocks_valid_first_request(self):
        self.fill()
        self.event('exit','exit_request',T+5,10)
        self.event('sold','exit_fill',T+6,10,cycle='exit',fee=10,gross=-85)
        with self.assertRaisesRegex(ValueError,'open loss or marks'):
            self.send(reserve('y','beta','ICP',MID,1))
    def test_gap_pin_and_snapshot_rollback_together(self):
        original=self.path.read_bytes()
        pin=self.pin
        self.fill()
        self.path.write_bytes(original)
        self.pin=pin
        self.send(reserve('y','beta','ICP',T+4,1))
        self.assertEqual(len(self.book()),1,'external freshness required')
if __name__=='__main__':unittest.main(verbosity=2)
