import unittest
from types import SimpleNamespace
from replay740 import pd,budget,execute
from attribution740 import shared

def tape(*rows):
    return pd.DataFrame(rows,columns=['price','qty','sell'])

class Replay(unittest.TestCase):
    def test_budget(self):
        self.assertEqual(budget(.04),.125)
        self.assertEqual(budget(.01),.25)
        with self.assertRaises(ValueError):
            budget(0)
    def test_partial(self):
        r=SimpleNamespace(side=1,fast=False,opening=100,symbol='ALGO',paid=0)
        a=tape((99.98,10,True),(99,2,True))
        v,p,g,f=execute(r,500,a,tape((100,5,True)))
        self.assertEqual(v,198)
        self.assertEqual(p,99.98)
    def test_short(self):
        r=SimpleNamespace(side=-1,fast=True,paid=.1)
        v,p,g,f=execute(r,200,tape((100,4,True)),tape((99,3,False)))
        self.assertAlmostEqual(g,2.2)
        self.assertAlmostEqual(f,(200+2*99)*.0007)
    def test_block(self):
        r=SimpleNamespace(side=-1,fast=True,paid=0,start=None)
        with self.assertRaises(ValueError):
            execute(r,200,tape((100,4,True)),tape((99,1,False)))
    def test_joint(self):
        a=pd.DataFrame(dict(start=pd.to_datetime(['2024-01-03','2024-01-04']),
            symbol=['ALGO','XRP'],net=[-4,-6],entry=[100,100]))
        self.assertEqual(shared(a,'D')['both'],0)
        self.assertEqual(shared(a,'W-SUN')['both_negative'],1)
