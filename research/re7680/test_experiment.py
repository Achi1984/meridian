import unittest
import pandas as pd
import numpy as np
from experiment import inputs, interest, sleeve, weight, windows, matched


class Tests(unittest.TestCase):
    def test_signal(self):
        # Breakout followed by a close below the prior ten lows.
        c = pd.Series([50.]*200+[51.,49.,50.,50.])
        for lag in (1,2):
            d = inputs(c,c,c,lag)
            self.assertEqual(list(d.phase[d.phase==1].index),[200+lag])

    def test_phase_veto(self):
        c = pd.Series([100.]*180+[40.]*20+[41.,42.])
        d = inputs(c,c,c,1)
        self.assertEqual((d.mix.iloc[-1],d.phase.iloc[-1]),(1,0))

    def test_cash(self):
        self.assertEqual(interest(1000,.4,3),0)
        self.assertAlmostEqual(interest(1000,4.5,3),120/365)
        d = pd.DataFrame(dict(opening=10,close=10,rate=4.5,mix=[0,1]),
                         index=pd.to_datetime(['2018-01-05','2018-01-08']))
        x = sleeve(d,'mix',1000,(0,.35),True)
        self.assertAlmostEqual(x[0].iloc[-1],1000+120/365-.70)

    def test_weight(self):
        a = pd.Series([.01,-.01]*126)
        self.assertAlmostEqual(weight(a/2,a),.5)
        self.assertEqual(weight(2*a,a),1)
        with self.assertRaises(ValueError):
            weight(a,a*0)

    def test_future(self):
        c = pd.Series(100+np.sin(np.arange(800)),index=pd.bdate_range('2013-01-01',periods=800))
        def first(x):
            return matched(inputs(x,x,x,1),'2015','2015','mix')[1][0][1]
        before = first(c)
        c.loc['2015':] *= 2
        self.assertEqual(before,first(c))

    def test_windows(self):
        x = pd.Series([1100.]*12+[1210.],index=pd.date_range('2015-01-01',periods=13,freq='MS'))
        np.testing.assert_allclose(windows(x),[.1,.1])
