import unittest
from types import SimpleNamespace
import numpy as np
import pandas as pd
from run30 import custom,ratio,trade

class Checks(unittest.TestCase):
    def setUp(self):
        self.bars=np.full((120,4),100.)
        self.row=(SimpleNamespace(entry=100.,exit=100.),self.bars,np.zeros(121),0,0)

    def test_priority(self):
        self.bars[5,1]=150.
        self.assertEqual(custom(self.row,5,7,0)[2],'warning')
        self.assertEqual(custom(self.row,6,7,0)[2],'stop')
        self.bars[5,:]=130.
        self.assertLess(custom(self.row,5,7,50)[1]['net'],-75.)

    def test_missing(self):
        r=dict(oi6=.1,prior=.1,oi24=.1,oi72=ratio(10,None),vol_delta=.2,depth_delta=np.nan)
        for k in ('full','joint','liquid'):
            self.assertIsNone(trade(r,k,7,0))

    def test_reconciliation(self):
        z=pd.read_csv('trades.csv')
        a=pd.read_csv('summary.csv').set_index(['group','rule'])
        np.testing.assert_allclose(z.price+z.credit-z.fees,z.net,atol=3e-8)
        np.testing.assert_allclose(z.groupby(['group','rule']).net.sum(),a.sort_index().net,atol=1e-6)
        self.assertFalse(z.duplicated(['coin','rule']).any())

    def test_disjoint(self):
        s=pd.read_csv('signals.csv')
        self.assertEqual(s.coin.nunique(),112)
        self.assertTrue((s.day<'2026-11-26').all())
        w=pd.read_csv('warnings.csv')
        self.assertTrue((w.h<w.base_exit).all())
        self.assertTrue((w[w.rule=='alert'].h>=4).all())
