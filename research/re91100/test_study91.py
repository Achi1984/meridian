import unittest
import pandas as pd
import numpy as np
import study91 as s
import europe


class Tests(unittest.TestCase):
    def test_calendar(self):
        with self.assertRaises(ValueError):
            s.combine(pd.Series([500]),pd.Series([500],index=[1]))

    def test_gold(self):
        np.testing.assert_allclose(s.gold(.25),[1/12,1/12,1/3,0])

    def test_breadth_boundary(self):
        c = pd.Series([100.]*205)
        self.assertEqual(s.paths(c,[199,200,201],[None,.4999,.5])[1],[1,.75,1])

    def test_reentry(self):
        c = pd.Series([100.]*200+[50.,150.,160.])
        a,b = s.paths(c,[200,201,202],[None]*3)
        np.testing.assert_array_equal(a,[.25,1,1])
        self.assertEqual(b,[.25,.5,.75])

    def test_btc(self):
        value,cash,f = s.trade(0.,50.,50.,.002)
        self.assertAlmostEqual(value+cash+f,50.)
        self.assertAlmostEqual(cash,0.)
        balance,cost,peak = s.satellite(pd.Series([10.,100.,1.]),[0.]*3,[950.,300.,950.],{0:1.},.001)
        self.assertAlmostEqual(peak,5)
        self.assertGreater(cost,0)
        self.assertGreater(balance.iloc[-1],50.)

    def test_order_time(self):
        ix = pd.bdate_range('2013-01-01','2015-03-31')
        x = pd.Series(100.,index=ix)
        dates = x.loc['2015':].index
        a = s.schedules(x,dates)[0]
        x.loc[dates] = 50.
        b = s.schedules(x,dates)[0]
        for k in a:
            if k!='RE91':
                np.testing.assert_array_equal(a[k][0],b[k][0])

    def test_euro(self):
        ix = pd.to_datetime(['2022-01-03','2022-01-04'])
        o = pd.DataFrame([[450,820,30],[450,820,33]],index=ix)
        eq,fees,n,missing,gains = europe.account(o,o,{0:s.THIRD},1000,1.,True)
        self.assertEqual(missing,1)
        self.assertEqual(n,2)
        self.assertAlmostEqual(gains.sum(),33.)
        self.assertAlmostEqual(eq[-1]-1000,33-fees)

    def test_insufficient_cash(self):
        o = pd.DataFrame([[1,1,1]],index=pd.to_datetime(['2022-01-03']))
        with self.assertRaises(ArithmeticError):
            europe.account(o,o,{0:s.THIRD},10,5.9,False)
