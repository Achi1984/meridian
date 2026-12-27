import unittest
import numpy as np
import pandas as pd
from rotation import ASSETS, replay, rotate, trend, price_terms, load


class RotationTest(unittest.TestCase):
    def test_sales_and_costs(self):
        dates=pd.bdate_range('2020-01-01',periods=5)
        prices=pd.DataFrame(100.,index=dates,columns=ASSETS)
        desired=pd.Series(['BTC','BTC','QQQ','QQQ','cash'],index=dates)
        eq,rows=replay(prices,desired,1000,1)
        self.assertEqual(rows[1][1],dates[3])
        self.assertEqual(rows[0][2],dates[2])
        self.assertAlmostEqual(eq[-1],(1000*.999/1.001-.35)*.9997/1.0003-.35)
        self.assertEqual(price_terms('SPY',2),(.0006,.70))

    def test_metal_executes_at_open(self):
        dates=pd.bdate_range('2020-01-01',periods=3)
        prices=pd.DataFrame({'GLD':[110.,110.,150.]},index=dates)
        opens=pd.DataFrame({'GLD':[100.,120.,140.]},index=dates)
        rule=pd.Series(['GLD','cash','cash'],index=dates)
        eq,_=replay(prices,rule,1000,1,opens)
        self.assertAlmostEqual(eq[-1],(1000-.35)*1.2*.9997/1.0003-.35)
        eq,_=replay(prices,pd.Series('GLD',index=dates),1000,1,opens)
        self.assertAlmostEqual(eq[-1],(1000-.35)*1.5*.9997/1.0003-.35)

    def test_lag_and_prefix(self):
        px=load().loc[:'2020']
        a=rotate(px)
        b=trend(px,'GLD')
        for n in [501,1002,1299]:
            self.assertTrue(a.iloc[:n].equals(rotate(px.iloc[:n])))
            self.assertTrue(b.iloc[:n].equals(trend(px.iloc[:n],'GLD')))
        for t in a.index[a.ne(a.shift())][1:]:
            i=a.index.get_loc(t)
            self.assertNotEqual(a.index[i-2].month,a.index[i-1].month)

    def test_ledger(self):
        scores=pd.read_csv('rot_scores.csv')
        trades=pd.read_csv('rot_trades.csv',parse_dates=['entry','exit'])
        self.assertLessEqual(trades.exit.max(),pd.Timestamp('2026-11-30'))
        self.assertTrue((trades.entry<trades.exit).all())
        for s in scores.itertuples():
            j=trades[(trades.market==s.market)&(trades.era==s.era)&
                     (trades.rule==s.rule)&(trades.stress==s.stress)]
            self.assertEqual(len(j),s.n)
            self.assertAlmostEqual(s.net,j.net.sum(),5)
            weeks=j.groupby(j.exit.dt.to_period('W-SUN')).net.sum()
            for v,ref in [(j.net,s.no5),(weeks,s.no5weeks)]:
                self.assertAlmostEqual(v.sum()-v.clip(lower=0).nlargest(5).sum(),ref,5)

if __name__=='__main__':
    unittest.main()
