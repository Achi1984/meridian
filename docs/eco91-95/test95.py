import unittest,tempfile
from dataclasses import replace
from concurrent.futures import ThreadPoolExecutor
from check import *

class EvidenceTests(unittest.TestCase):
    def setUp(self):
        self.bars=[Bar(BAR*(1000+i),D(10),D(11),D(9),D(10),D(5),True) for i in range(97)]
        self.bars[-1]=replace(self.bars[-1],c=D(9),volume=D(15))
        self.t=1097*BAR
        self.e=receive(self.bars,self.t+1)
        self.args=dict(key=self.e.key,received=self.t+2,decision=self.t+3,arrival=self.t+4,
            executed=self.t+5,confirmed=self.t+6,expiry=self.t+7,requested=2,filled=2,price=D('9.5'))
    def test_confirmed(self):
        self.assertEqual(validate_fill(self.e,**self.args),D('9.5'))
    def test_invalid(self):
        for k,v in [('received',None),('executed',self.t),('decision',self.t+2),('arrival',self.t+6),
                    ('expiry',self.t+5),('filled',1),('key','wrong'),('price',D('NaN')),('confirmed',LIMIT)]:
            with self.subTest(k=k),self.assertRaises(ValueError):validate_fill(self.e,**(self.args|{k:v}))
    def test_bars(self):
        for seq in [self.bars[:-1],self.bars+[self.bars[-1]],self.bars[:-1]+[self.bars[-2]],
                    self.bars[:-1]+[replace(self.bars[-1],final=False)]]:
            with self.assertRaises(ValueError):receive(seq,self.t+1)
        with self.assertRaises(ValueError):receive(self.bars,self.t-1)
    def test_no_match(self):
        with self.assertRaises(ValueError):validate_fill(replace(self.e,matched=False),**self.args)
    def test_four(self):
        a=algo()
        self.assertEqual(len(a),4)
        self.assertTrue(all(not r['verified'] and r['fill'] is None for r in a))
    def test_tape(self):
        self.assertTrue(all(x['before_receipt_ms']>0 for x in stops()))
        self.assertIsNone(tape()['fill'])
    def test_gold(self):
        self.assertEqual(gold_check(100000,4000,10,1,1,1,50000),40000)
        for args in [(100000,4000,11,1,1,1,50000),(99999,4000,10,1,1,1,50000),
                     (100000,4000,10,1,3,1,50000),(100000,4000,1,10,1,1,39999),
                     (100000,4000,10,None,1,1,50000)]:
            with self.assertRaises(ValueError):gold_check(*args)
        self.assertEqual(len(gold()),2)
class BudgetTests(unittest.TestCase):
    def setUp(self):
        t=tempfile.TemporaryDirectory()
        self.addCleanup(t.cleanup)
        self.db=Path(t.name)/'test.db'
        initialize(self.db,100,70,{'A':'X','B':'X','C':'Y'})
    def test_restart_and_limits(self):
        reserve(self.db,'K1','A',60)
        for key,s,n in [('K2','A',1),('K1','B',1),('K2','B',11),('K3','C',41),('K4','D',1),('K5','B',0)]:
            with self.assertRaises(ValueError):reserve(self.db,key,s,n)
        reserve(self.db,'K2','B',10)
        reserve(self.db,'K3','C',30)
    def test_loss(self):
        self.db.unlink()
        with self.assertRaises(sqlite3.OperationalError):reserve(self.db,'K','A',1)
        self.assertFalse(self.db.exists())
    def test_existing(self):
        with self.assertRaises(FileExistsError):initialize(self.db,999,999,{'A':'Y'})
    def test_race(self):
        def attempt(i):
            try:reserve(self.db,'KEY'+str(i),'A',5)
            except ValueError as e:
                if str(e)!='duplicate':raise
                return 0
            return 1
        with ThreadPoolExecutor(8) as pool:self.assertEqual(sum(pool.map(attempt,range(32))),1)
    def test_global(self):
        def attempt(s):
            try:reserve(self.db,'ID'+s,s,65)
            except ValueError as e:
                if str(e)!='budget':raise
                return 0
            return 1
        with ThreadPoolExecutor(2) as pool:self.assertEqual(sum(pool.map(attempt,['A','C'])),1)
