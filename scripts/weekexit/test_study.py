import unittest
import numpy as np
from study import simulate,warnings,leg,account

class TestExit(unittest.TestCase):
    def setUp(self):
        self.q,self.m,self.v,self.oi=np.ones((4,2,121))
        self.p,self.r=np.zeros((2,2,121))
        self.legs=self.q,self.m,self.p,self.r,self.v,self.oi
        self.weights=[(.01,-1)]

    def sim(self,rule,fee=0):
        return simulate(1000,self.weights,self.legs,rule,fee)

    def test_roundtrip(self):
        self.assertAlmostEqual(self.sim(12,.001)['net'],-.6)
        self.assertAlmostEqual(self.sim(12,.002)['net'],-1.2)

    def test_late_fill(self):
        self.m[1,1]=.95
        self.q[1,3]=1.1
        t=self.sim('even')
        self.assertEqual(t['exit_hour'],3)
        self.assertAlmostEqual(t['net'],-15)
        self.assertAlmostEqual(t['giveback'],22.5)

    def test_both_thirds_and_funding(self):
        self.m[1,1:]=.94
        self.q[1,2]=.97
        self.p[0,2:4]=.01
        t=self.sim('scale')
        self.assertEqual(t['thirds'],2)
        self.assertAlmostEqual(t['net'],3-1.5-.5)
        self.assertEqual(t['exit_hour'],120)

    def test_liquidation_first(self):
        self.m[1,1]=.92
        self.m[1,3]=10
        self.assertEqual(self.sim('even')['reason'],'liquidation')

    def test_flags(self):
        self.v[1,6:12]=.5
        self.oi[1,12]=.7
        self.r[0,12]=.01
        def flags():
            return warnings(np.array([150,-150]),self.m,self.r,self.v,self.oi)[12].tolist()
        self.assertEqual(flags(),[True,True,True,False])
        self.v[:,12:]=100
        self.oi[:,13:]=100
        self.assertEqual(flags(),[True,True,True,False])
        self.oi[1,12]=np.nan
        self.assertFalse(flags()[1])

    def test_flow_next_hour(self):
        self.m[1,1]=.92
        self.v[1,6:12]=.5
        self.oi[1,12]=.7
        self.r[0,12]=.01
        self.assertEqual(self.sim('flow')['exit_hour'],13)

    def test_gaps(self):
        events=[[i,8,.01] for i in range(0,121,8)]
        raw=[[[1,1]]*121,[1]*121,events,[]]
        self.assertAlmostEqual(leg(raw)[2].sum(),.15)
        events.pop(3)
        with self.assertRaisesRegex(ValueError,'funding gap'):
            leg(raw)
        raw[0][5]=None
        with self.assertRaisesRegex(ValueError,'quotes'):
            leg(raw)

    def test_replay_skip(self):
        rows=[(d,self.weights,self.legs) for d in range(7)]
        t,log=account(rows,12,.001,range(5))
        self.assertEqual(t['n'],2)
        self.assertAlmostEqual(log[0]['balance'],999.4)
