import unittest
from types import SimpleNamespace
from replay680 import pd,fill
from report680 import portfolio

def tape(*rows):
    return pd.DataFrame(rows,columns=['price','qty','sell'])

class Replay(unittest.TestCase):
    def test_strict(self):
        r=SimpleNamespace(side=1,vol=2,opening=100,symbol='SOL',paid=0)
        a=tape((99.98,20,True),(99,10,False))
        self.assertEqual(fill(r,a,a)['entry'],0)
    def test_short(self):
        r=SimpleNamespace(side=-1,vol=5,opening=100,symbol='SOL',paid=.2)
        f=fill(r,tape((100,20,True)),tape((99,20,False)))
        self.assertAlmostEqual(f['net'],12-1990*.0007)
    def test_partial(self):
        r=SimpleNamespace(side=-1,vol=2,opening=100,symbol='SOL',paid=0)
        self.assertAlmostEqual(fill(r,tape((101,2,False)),tape((99,4,False)))['entry'],202)
    def test_exit(self):
        r=SimpleNamespace(side=1,vol=6,start=None,opening=100,symbol='SOL',paid=0)
        with self.assertRaises(ValueError):
            fill(r,tape((100,10,False)),tape((99,1,True)))
    def test_history(self):
        d=pd.DataFrame(dict(start=pd.date_range('2026-01-01',periods=32,freq='120min'),entry=1000,net=5))
        self.assertEqual(portfolio(d,'net',1)['active'],1)
    def test_shared(self):
        d=pd.DataFrame(dict(start=[pd.Timestamp('2026-01-01')]*8,entry=1000,net=8))
        r=portfolio(d,'net',8)
        self.assertEqual(r['groups'],1)
        self.assertAlmostEqual(r['fixed'],2)
    def test_incomplete(self):
        r=SimpleNamespace(side=-1,vol=5,opening=100,symbol='SOL',paid=0)
        f=fill(r,tape((100,20,True)),tape((99,2,False)),tape((99,10,False)))
        self.assertIsNone(f['net'])
        self.assertAlmostEqual(f['exit_share'],.2)
        self.assertGreater(f['late'],0)
        self.assertEqual(portfolio(pd.DataFrame([f]),'net',1)['status'],'incomplete')
