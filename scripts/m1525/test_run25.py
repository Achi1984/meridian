import unittest
from types import SimpleNamespace
import numpy as np
import pandas as pd
from run25 import classify,replay

class Test25(unittest.TestCase):
    def setUp(self):
        self.bars=np.full((120,4),100.)
        self.bars[3,:]=106.
        self.row=(SimpleNamespace(entry=100.,exit=100.),self.bars,np.zeros(121),0,0)

    def test_execution_before_high(self):
        self.bars[4,1]=121
        _,m,r=replay(self.row,'squeeze',7,0)
        self.assertEqual((r,m['hour']),('squeeze',4))
        self.assertAlmostEqual(m['net'],-.35)

    def test_gap(self):
        self.bars[4,:]=120
        _,m,r=replay(self.row,'squeeze',7,50)
        self.assertEqual(r,'stop')
        self.assertLess(m['net'],-51)

    def test_earlier_stop(self):
        self.bars[3,1]=112
        _,m,r=replay(self.row,'squeeze',7,0)
        self.assertEqual((r,m['hour']),('stop',3))

    def test_time_order(self):
        rows=[dict(day='2025-01-0'+str(i),volume=i,depth=i,oi=0,move=-.1)
              for i in [6,6,7,5,4,3,2,1]]
        classify(rows)
        self.assertEqual(rows[0]['history'],5)
        self.assertEqual(rows[0]['v_min'],3)
        self.assertFalse(rows[0]['rising'])
        self.assertFalse(rows[3]['liquid'])

    def test_ledger(self):
        t=pd.read_csv('trades.csv')
        a=pd.read_csv('summary.csv').set_index('rule')
        np.testing.assert_allclose(t.net,t.price+t.credit-t.fees,atol=3e-8)
        np.testing.assert_allclose(t.groupby('rule').net.sum(),a.sort_index().net,atol=1e-6)
        self.assertFalse(t.duplicated(['rule','coin']).any())
