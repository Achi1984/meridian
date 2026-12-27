import sqlite3
import tempfile
from pathlib import Path
from unittest import TestCase
from durable70 import create,signal_key,submit,snapshot
from test_race68 import BUDGET,UNIT,RESERVE,FILL,JOURNAL,TERMINAL

class BoundaryTests(TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.p=Path(tmp.name)/'synthetic.db'
        create(self.p,BUDGET)
        submit(self.p,RESERVE)
    def stop(self,e):
        before=snapshot(self.p)
        self.assertRaises(ValueError,submit,self.p,e)
        self.assertEqual(snapshot(self.p),dict(before,blocked=True))
        self.assertRaises(ValueError,submit,self.p,['reserve',9,1,1,1])
    def test_incomplete(self):
        submit(self.p,FILL)
        submit(self.p,TERMINAL)
        for i in range(3):
            s=snapshot(self.p)
            self.assertEqual((s['available'],s['held']),(0,7*UNIT))
    def test_unknown(self):
        self.stop(['fill',2,1,3,200,1,1])
    def test_late(self):
        submit(self.p,['terminal',1,[0,0,0,0]])
        self.stop(FILL)
    def test_wrong_journal(self):
        submit(self.p,FILL)
        submit(self.p,TERMINAL)
        self.stop(['journal',1,[[1,9002,10000,3,14]]])
    def test_empty_needs_both(self):
        submit(self.p,['journal',1,[]])
        self.assertEqual(snapshot(self.p)['held'],BUDGET)
        submit(self.p,['terminal',1,[0,0,0,0]])
        self.assertEqual(snapshot(self.p)['available'],BUDGET)
    def test_global_execution_id(self):
        submit(self.p,FILL)
        submit(self.p,JOURNAL)
        submit(self.p,TERMINAL)
        submit(self.p,['reserve',2,2,10000,14])
        self.stop(['fill',2,1,9001,10000,1,7])
    def test_conflict(self):
        self.stop(['reserve',1,9,10000,14])
    def test_duplicate_after_final(self):
        for e in [FILL,JOURNAL,TERMINAL]:submit(self.p,e)
        for e in [RESERVE,FILL,TERMINAL,JOURNAL]:
            self.assertEqual(submit(self.p,e),'DUPLICATE')
        self.assertEqual(snapshot(self.p)['spent'],3*UNIT)
    def test_id(self):
        k=signal_key(1,2,3)
        self.assertNotEqual(k,signal_key(1,3,2))
        self.assertRaises(ValueError,signal_key,1,2,1000000)
        self.assertRaises(ValueError,signal_key,1,True,2)
        e=['reserve',k,5,10000,14]
        self.assertEqual(submit(self.p,e),'NEW')
        submit(self.p,['terminal',1,[0,0,0,0]])
        submit(self.p,['journal',1,[]])
        self.assertEqual(submit(self.p,e),'DUPLICATE')
        self.assertEqual(snapshot(self.p)['orders'][k],'BUDGET')
    def test_no_recreate(self):
        self.assertRaises(FileExistsError,create,self.p,BUDGET)
        self.p.unlink()
        self.assertRaises(sqlite3.Error,submit,self.p,RESERVE)
        self.assertFalse(self.p.exists())
    def change(self,sql):
        db=sqlite3.connect(self.p)
        db.execute(sql)
        db.commit()
        db.close()
        self.assertRaises(ValueError,snapshot,self.p)
        self.assertRaises(ValueError,submit,self.p,RESERVE)
    def test_truncate(self):self.change('delete from events')
    def test_damage(self):self.change("update events set body='[]'")
    def test_budget_edit(self):self.change('update meta set budget=1')
