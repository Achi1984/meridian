import unittest
from types import SimpleNamespace
import numpy as np
import pandas as pd
from run20 import leg, side

class Replay(unittest.TestCase):
    def setUp(self):
        self.bars=np.full((120,3),100.)
        self.rates=np.zeros(121)
        self.row=(SimpleNamespace(entry=100.,exit=100.),self.bars,self.rates,None,None)

    def test_gap(self):
        for s in (-1,1):
            self.bars[3,:]=100-20*s
            _,m=leg(self.row,s,7,50)
            self.assertEqual(m['hour'],3)
            self.assertLess(m['net'],-50.)

    def test_funding(self):
        self.rates[-1]=.01
        for s in (-1,1):
            self.assertAlmostEqual(leg(self.row,s,7,0)[1]['net'],-.35-2.5*s)

    def test_tie(self):
        r=dict(move=-.05,btc=-.05,eth=.05)
        self.assertEqual(side(r,'both'),0)
        self.assertEqual(side(r,'eth'),-1)

    def test_frozen(self):
        z=pd.read_csv('trades.csv')
        np.testing.assert_allclose(z.net,z.price+z.credit-z.fees,atol=3e-8)
        f=z.query("mode=='book' and rule=='down'")
        self.assertEqual(len(f),47)
        self.assertAlmostEqual(f.net.sum(),424.63516843,places=5)
        w=pd.read_csv('weeks.csv').set_index('week')
        np.testing.assert_allclose(f.groupby('week').net.sum(),w.sort_index().net,atol=3e-8)
        self.assertAlmostEqual(w.head(5).net.sum(),453.74621733,places=5)
