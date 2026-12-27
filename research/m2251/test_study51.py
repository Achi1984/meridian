import unittest
import numpy as np
import pandas as pd
from study51 import loss,budget,returns,gold,capped


class Research(unittest.TestCase):
    def test_calendar(self):
        for x,y in [([1],[]),([],[]),([1],[np.nan])]:
            with self.assertRaises(ValueError):
                loss(x,y)

    def test_runs(self):
        self.assertEqual(loss([-1,-1,0,-1],[-1,-1,-1,-1]),(3,4,3,2,-1))
        self.assertEqual(loss([0,1],[-1,0]),(0,1,0,0,None))

    def test_vol(self):
        v,w=budget([[.01,-.01,0],[.02,-.02,0]])
        np.testing.assert_allclose(w,[1,.5])
        np.testing.assert_allclose(v*w,v.min())
        with self.assertRaises(ValueError):
            budget([[.01,.01]])

    def test_gold_ticket(self):
        f=pd.DataFrame({'GLD':[100.,100.]})
        for m in (1,2):
            s=gold(f,500,m)
            self.assertAlmostEqual(500-s.iloc[-1],m*(.70+.0006*s.iloc[0]))

    def test_returns(self):
        np.testing.assert_allclose(returns([900,990]),[-.1,.1])
        with self.assertRaises(ValueError):
            returns([1000,0])

    def test_scaled_cap(self):
        frame=pd.DataFrame(np.ones((3,4)))
        c=np.array([300.,300.,300.])
        a=np.array([[0,150,0,0]]*3)
        v=capped(frame,{1:np.array([0.,1.,0.,0.])},c,a,200.,1)
        self.assertAlmostEqual(v[1],(200-.35)/(1+.0003*.25))
        self.assertLess(v[2],v[1])
