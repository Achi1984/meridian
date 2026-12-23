import unittest
import numpy as np
from signals import exits,weights,result

class TestRules(unittest.TestCase):
    def setUp(self):
        self.a=np.tile([100.,100.,100.,100.,100.,60.],(80,1))
    def run_case(self,oi=1,fund=0):
        return exits(self.a,100.,100.,.2,oi,fund)
    def test_exact(self):
        self.a[0,1]=110
        self.assertEqual(self.run_case()['fixed'][0],1)
        self.assertEqual(self.run_case()['vol'][0],80)
    def test_trailing(self):
        self.a[5,2]=90
        self.a[5,1]=115
        self.assertEqual(self.run_case()['trail'][0],7)
    def test_pressure(self):
        self.a[59,1]=self.a[59,3]=103
        self.assertEqual(self.run_case()['squeeze'][0],61)
        self.assertEqual(self.run_case(0,0)['squeeze'][0],80)
        self.assertEqual(self.run_case(0,-1)['squeeze'][0],61)
    def test_gap(self):
        self.a[0,1]=120
        self.a[1,0:2]=135
        self.assertEqual(self.run_case()['combo'][:2],(1,135))
    def test_notional(self):
        self.assertEqual(weights('combo',0,'up'),(0,0))
        self.assertEqual(weights('combo',60000,'up'),(40,20))
        self.assertAlmostEqual(sum(weights('eth',0,'up')),100)
    def test_sign(self):
        net,cost=result(100,100,60,30,100,100,.01,.01)
        self.assertAlmostEqual(net,.12)
        self.assertAlmostEqual(cost,.18)
