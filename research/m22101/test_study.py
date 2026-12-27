import unittest
import numpy as np
import pandas as pd
from portfolio141 import block,stress,downside,weeks
from diagnose101 import diagnose
from marks141 import carry_path


class Study(unittest.TestCase):
    def test_downside(self):
        self.assertEqual(downside([-1]*6,[1,2,-1,1,1,8]),(6,1,12,4))
        self.assertEqual(downside([0,2],[4,-1]),(0,0,0,0))

    def test_ex5(self):
        self.assertEqual(stress([1,2,3,4,5,6,-3]),-2)
        self.assertEqual(stress([0,-3]),-3)

    def test_block(self):
        np.testing.assert_allclose(block([.5]*7),[.5,.5])

    def test_week(self):
        day=86400000
        x=weeks(pd.Series([4*day,18*day]),pd.Series([2,4]),4*day,19*day)
        np.testing.assert_equal(x,[2,0,4])
        with self.assertRaises(ValueError):
            weeks(pd.Series([19*day]),pd.Series([1]),4*day,19*day)

    def test_signals(self):
        r=dict(symbol='ETH',side=1,at=1,exit=3,size=100.,fee=1.,credit=0.,gross=3.,net=2.)
        rows=[dict(r,account='a'),dict(r,account='b'),dict(r,account='a',at=2,gross=-1.,net=-2.)]
        v=diagnose(rows)['kinds']
        self.assertAlmostEqual(v.net.iloc[1],0)
        self.assertAlmostEqual(v.net.iloc[0],2/3)
        with self.assertRaises(ValueError):
            diagnose(rows+rows[:1])

    def test_funding_interval(self):
        trade=dict(entry_ms=1,exit_ms=3,leg=100.,spot_in=1.,perp_in=1.,net=.72)
        v=carry_path(pd.DataFrame([trade]),([1]*5,[1]*5,{1:.1,3:.01}),np.arange(5),7)
        np.testing.assert_allclose(v,[0,-.28,-.28,.72,.72])

    def test_missing_open_no_fill(self):
        trade=dict(entry_ms=1,exit_ms=3,leg=100.,spot_in=1.,perp_in=1.,net=.72)
        v=carry_path(pd.DataFrame([trade]),({1:1,3:1},[1]*5,{2:.01}),np.arange(5),7)
        self.assertTrue(np.isnan(v[2]))
        self.assertAlmostEqual(v[3],.72)
