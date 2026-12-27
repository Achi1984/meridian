import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
import adapter as a
import reconcile
from archive_check import timeline

class Cut(unittest.TestCase):
    def setUp(self):
        self.t=a.STOP-a.DAY*2+900000
        self.end=self.t+a.DAY
        self.order=(self.t,'ETH',10.,(self.end,12.,.1),None)

    def test_calendar(self):
        a.validate([self.order],False)
        for t in (a.STOP,a.STOP+1,a.MID-1,a.MID+27*a.DAY):
            with self.assertRaises(ValueError):
                a.validate([(t,'ALGO',1,(t+60000,1,0),None)],False)
        for stop in (a.STOP,a.STOP+60000,self.t):
            with self.assertRaises(ValueError):
                a.validate([(self.t,'ALGO',1,(stop,1,0),None)],False)

    def test_day(self):
        for start,end in ((self.t,self.end-1),(self.t+1,self.end+1)):
            with self.assertRaises(ValueError):
                a.validate([(start,'ETH',1,(end,1,0),None)],False)

    def test_windows(self):
        for flag in (1,0,None,True):
            with self.assertRaises(ValueError): a.validate([self.order],flag)

    def test_duplicate(self):
        with self.assertRaises(ValueError):a.validate([self.order]*2,False)
        with self.assertRaises(ValueError):timeline([self.t,self.t],'duplicate')

    def test_corruption(self):
        with TemporaryDirectory() as d:
            p=Path(d)/'archive.zip'
            p.write_bytes(b'changed')
            with self.assertRaisesRegex(ValueError,'digest'):
                with a.archive(p): self.fail()

    def test_sale(self):
        with self.assertRaises(ValueError):
            a.validate([(self.t,'ALGO',1,(self.end,2,0),(self.end,2,0))],False)
        with self.assertRaises(ValueError):
            a.validate([(self.t,'ALGO',1,(self.end,2,float('nan')),None)],False)

    def test_cost(self):
        with self.assertRaises(ValueError):a.original_inputs([self.order],0)
        data,changes=a.original_inputs([self.order],7)
        self.assertFalse(changes)
        for i,bp in enumerate((7,14),2):
            self.assertAlmostEqual(data['long'][0][i],(2-.1-22*bp/10000)/10)

    def test_leg(self):
        row=dict(entry=self.t,exit=self.end,symbol='ETH',qty=1,price_in=10,
                 price_out=12,fees=.0154,funding=.1,net=1.8846)
        reconcile.compare([row],[row])
        for k in ('qty','fees','net','funding','exit','price_in','price_out'):
            with self.assertRaises(ValueError):
                reconcile.compare([row],[dict(row,**{k:row[k]+1})])
        with self.assertRaises(ValueError):reconcile.compare([row],[])

class ExternalLedger(unittest.TestCase):
    def test_exact_budget(self):
        from copilot_ledger import verify
        t=1706746500000
        for bp in (7,14):
            qty=500/(1+bp/10000)
            def order(q):
                fee=q*2*bp/10000
                return dict(symbol='ETH',entry=t,exit=t+a.DAY,price_in=1,
                            price_out=1,fees=fee,funding=0,net=-fee,qty=q)
            self.assertEqual(verify([order(qty)],bp)[0],1)
            with self.assertRaises(ValueError):verify([order(qty+.01)],bp)

    def test_boundary_and_wrong_fees(self):
        from copilot_ledger import verify
        t=a.STOP-a.DAY
        row=dict(symbol='ALGO',entry=t,exit=a.STOP,price_in=1,price_out=1,
                 fees=.014,funding=0,net=-.014,qty=10)
        with self.assertRaises(ValueError):verify([row],7)
        with self.assertRaises(ValueError):verify([dict(row,exit=t+60000,fees=.01)],7)

class NegativeProof(unittest.TestCase):
    def test_pins(self):
        for name in ('m19183.py','source_files.sha256','scores195.csv'):
            with self.assertRaises(ValueError): a.pinned(a.HERE/name,'0'*64)

    def test_late_bar(self):
        with self.assertRaises(ValueError):timeline([a.STOP-1,a.STOP],'cutoff')

    def test_shifted_trade(self):
        t=a.MID+31*a.DAY
        row=dict(entry=t,exit=t+60000,symbol='ALGO',qty=10,price_in=1,price_out=1,
                 fees=.014,funding=0,net=-.014)
        with self.assertRaises(ValueError):
            reconcile.compare([row],[dict(row,entry=t+1)])
