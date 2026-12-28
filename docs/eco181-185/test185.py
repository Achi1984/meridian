import unittest,csv
from decimal import Decimal as D
from clock import run,root,read
from receipt185 import Evidence, Stamp
class Tests(unittest.TestCase):
    def setUp(self):
        self.b=1797931800000
        self.e=Evidence()
        self.x=Stamp('inputs_final',self.b,0,'exchange','v1')
    def test_receipt(self):
        for h in (120,240):
            for i,k in enumerate(self.e.stages):
                self.assertIsNone(self.e.lag(h,self.b))
                self.e.append(h,self.b,Stamp(k,self.b+100*i,int(i>0),'s'+str(i),'v1'))
            self.assertEqual(self.e.lag(h,self.b),(299,301))
    def test_duplicates(self):
        self.e.append(120,self.b,self.x)
        self.assertFalse(self.e.append(120,self.b,self.x))
        with self.assertRaises(ValueError):self.e.append(120,self.b,Stamp('inputs_final',self.b+1,0,'exchange','v1'))
    def test_revision(self):
        self.e.append(240,self.b,self.x)
        with self.assertRaises(ValueError):self.e.append(240,self.b,Stamp('inputs_received',self.b+1,0,'archive','v2'))
    def test_uncertainty(self):
        self.e.append(240,self.b,self.x)
        self.e.append(240,self.b,Stamp('inputs_received',self.b+100,10,'archive','v1'))
        with self.assertRaises(ValueError):self.e.append(240,self.b,Stamp('signal_created',self.b+111,5,'model','v1'))
    def test_scope(self):
        for h,b in [(60,self.b),(120,self.b+1),(240,1798758000000)]:
            with self.assertRaises(ValueError):self.e.append(h,b,self.x)
    def test_missing(self):
        with self.assertRaises(ValueError):self.e.append(120,self.b,Stamp('signal_received',self.b,0,'log','v1'))
    def test_historical(self):
        rows=run()
        self.assertTrue(all(x['signal_received_ms'] is None for x in rows))
        self.assertEqual(sum(x['slot_delta']<0 for x in rows),2)
    def test_capital(self):
        with (root/'verify185/ranking.csv').open() as f:rows=list(csv.DictReader(f))
        self.assertEqual(len(set(x['account'] for x in rows)),21)
        for x in rows:
            a=read('raw160/accounts/'+x['account']+'.json')
            self.assertAlmostEqual(float(x['net']),a.get('realized',a['net']),places=7)
        self.assertEqual(sum(D(x['net']) for x in rows).quantize(D('.01')),D('-642.09'))
        self.assertEqual(sum(D(x['net'])<0 for x in rows),13)
if __name__=='__main__':unittest.main()
