import unittest
import pandas as pd
import numpy as np
from study import inputs,trade,replay,drawdown,summary

class Accounts(unittest.TestCase):
    def test_signal_lag(self):
        c=pd.Series([100.]*21+[102.,103.,98.,97.,96.])
        d=inputs(c,c)
        self.assertEqual(list(d.normal.iloc[-5:]),[0,1,1,0,0])
        self.assertEqual(list(d.delay.iloc[-5:]),[0,0,1,1,0])
    def test_current_price_cannot_set_weight(self):
        c=pd.Series(np.arange(400.)+100)
        d=inputs(c,c)
        c.iloc[-1]=50.
        self.assertAlmostEqual(d.target.iloc[-1],inputs(c,c).target.iloc[-1])
    def test_weight_after_cost(self):
        cash,q,b,k,_=trade(1000,0,0,100,.5,.0003,.35)
        self.assertAlmostEqual(cash,q*100)
        self.assertAlmostEqual(b,cash+k)
        cash,q,b,k,_=trade(cash,q,b,155,.25,.0003,.35)
        self.assertAlmostEqual(cash,3*q*155)
    def test_flat(self):
        d=pd.DataFrame(dict(opening=[10.]*3,close=[10.]*3,target=[.5]*3,normal=[1.]*3,delay=[0.]*3),
                       index=pd.date_range('2025-12-30',periods=3))
        eq,sales,fees=replay(d,'hold','base')
        self.assertAlmostEqual(eq.iloc[-1],1000-fees)
        self.assertEqual(len(sales),1)
        self.assertGreater(drawdown(np.r_[1000,eq]),0)
    def test_realized_week_differs(self):
        eq=pd.Series([1050.,1020.],index=pd.to_datetime(['2025-12-05','2025-12-12']))
        self.assertEqual(summary(eq,[(eq.index[-1],20.)],0)[4:6],(0.,-30.))
