"""Independent follow-up to review.py. Tests synthetic ECO169 storage pairs."""
import sys,sqlite3,unittest
from contextlib import closing
from concurrent.futures import ThreadPoolExecutor
from tempfile import TemporaryDirectory
from pathlib import Path
import review
from review import CAP,reserve,T,MID
sys.path[:0]=[str(review.root/k) for k in ('end170','eco166-170')]
from safe import create_pair,transact

class FollowUp(review.Baseline):
    def setUp(self):
        self.home=TemporaryDirectory()
        self.addCleanup(self.home.cleanup)
        self.path=Path(self.home.name)/'synthetic.db'
        self.witness=Path(self.home.name)/'witness.db'
        self.pin=create_pair(self.path,self.witness,CAP,['alpha','beta'])
    def send(self,e,m=None):
        self.pin=transact(self.path,self.witness,self.pin,e,{} if m is None else m,10)
    def checkpoint(self):
        with closing(sqlite3.connect(self.witness)) as db:
            return db.execute('select count,pin from checkpoint').fetchone()
    def test_race_and_pin(self):
        def attempt(k):
            try:return transact(self.path,self.witness,self.pin,reserve(k,k,size=3),{},10)
            except ValueError as exc:self.assertIn('stale pin',str(exc))
        with ThreadPoolExecutor(2) as workers:
            pins=[s for s in workers.map(attempt,['alpha','beta']) if s]
        self.assertEqual(len(pins),1)
        self.assertEqual(len(self.book()),1)
        self.assertEqual(self.checkpoint(),(1,pins[0]))
    def test_gap_prefill_mark_accepted(self):
        self.fill()
        with self.assertRaisesRegex(ValueError,'before last fill'):
            self.send(reserve('y','beta','ICP',T+4,1),{'x':(T+1,100)})
        self.assertEqual(self.checkpoint(),(2,self.pin))
        self.send(reserve('y','beta','ICP',T+4,1),{'x':(T+4,100)})
    def test_gap_day_roll_blocks_valid_first_request(self):
        self.fill()
        self.event('exit','exit_request',T+5,10)
        self.event('sold','exit_fill',T+6,10,cycle='exit',fee=10,gross=-85)
        self.send(reserve('y','beta','ICP',MID,1))
        self.assertEqual(self.checkpoint(),(5,self.pin))
    def test_gap_pin_and_snapshot_rollback_together(self):
        original=self.path.read_bytes()
        pin=self.pin
        self.fill()
        self.path.write_bytes(original)
        self.pin=pin
        with self.assertRaisesRegex(ValueError,'checkpoint mismatch'):
            self.send(reserve('y','beta','ICP',T+4,1))
        self.assertEqual(len(self.book()),0)
    def test_partial_fill_needs_price_after_latest_fill(self):
        self.send(reserve())
        self.event('e','entry_fill',T+2,2,fee=2)
        self.event('f','entry_fill',T+5,4,fee=4)
        with self.assertRaisesRegex(ValueError,'before last fill'):
            self.send(reserve('y','beta','ICP',T+6,1),{'x':(T+4,100)})
    def test_midnight_carries_open_exposure(self):
        self.fill()
        self.event('fund','funding',MID-1,funding=99)
        with self.assertRaisesRegex(ValueError,'pool'):
            self.send(reserve('y','beta','ICP',MID,6),{'x':(MID,100)})
        self.send(reserve('y','beta','ICP',MID,5),{'x':(MID,100)})
    def test_no_witness_means_no_new_reservation(self):
        self.witness.unlink()
        with self.assertRaises(sqlite3.Error):self.send(reserve())
        self.assertEqual(self.book(),[])
        self.assertFalse(self.witness.exists())
    def test_limit_joint_rollback_including_witness(self):
        # A co-located rollback can still revert everything. Never trust a shared backup as independent.
        original,checkpoint,pin=self.path.read_bytes(),self.witness.read_bytes(),self.pin
        self.fill()
        self.path.write_bytes(original)
        self.witness.write_bytes(checkpoint)
        self.pin=pin
        self.send(reserve('y','beta','ICP',T+4,1))
        self.assertEqual(self.checkpoint(),(1,self.pin))
        self.assertEqual(len(self.book()),1)
if __name__=='__main__':unittest.main(verbosity=2)
