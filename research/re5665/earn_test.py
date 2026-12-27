import unittest
import pandas as pd
import numpy as np
from earn import dates, load_data, account, FEES, ERAS


class EarningsTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.px,cls.events=load_data()

    def test_calendar(self):
        idx=pd.bdate_range('2020-01-03',periods=9)
        self.assertEqual(dates(idx,idx[0]),(1,2,7))
        self.assertEqual(dates(idx,idx[0]+pd.Timedelta(days=1)),(1,2,7))
        with self.assertRaises(ValueError):
            dates(idx,idx[4])

    def test_calendar_count(self):
        yearly=self.events.groupby(['ticker',self.events.filing.dt.year]).size()
        self.assertEqual(len(yearly),72)
        self.assertTrue(yearly.eq(4).all())
        self.assertLess(self.px.index.max(),pd.Timestamp('2026-12-01'))

    def test_rebuild(self):
        for era,(start,end) in ERAS.items():
            px=self.px.loc[start:end]
            for cost,(rate,fixed) in FEES.items():
                scores,trades=account(self.px,self.events,era,'earn-positive',cost)
                total=0.
                for ticker,g in trades.groupby('ticker'):
                    value=1000/6
                    for t in g.itertuples():
                        i=px.index.get_loc(t.entry)
                        j=px.index.get_loc(t.exit)
                        self.assertEqual(j-i,5)
                        self.assertEqual(px.index[i-1],t.signal)
                        self.assertLess(t.filing,t.signal)
                        self.assertGreater(px.close[ticker].iat[i-1],px.close[ticker].iat[i-2])
                        a,b=px.open[ticker].iat[i],px.open[ticker].iat[j]
                        div=px.dividends[ticker].iloc[i+1:j+1].sum()
                        value=(value-fixed)*((b/a)*(1-rate)+div/a)/(1+rate)-fixed
                    total+=value-1000/6
                self.assertAlmostEqual(total,scores[4],places=7)

    def test_no_future_filter(self):
        _,a=account(self.px,self.events,'early','earn-positive','base')
        b=self.px.copy()
        b.loc[a.exit.iloc[0],('open',a.ticker.iloc[0])]*=.9
        _,c=account(b,self.events,'early','earn-positive','base')
        np.testing.assert_array_equal(a.entry,c.entry)


if __name__=='__main__':
    unittest.main()
