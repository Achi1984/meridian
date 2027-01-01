import unittest
import pandas as pd
from depth import legs,match


class DepthTests(unittest.TestCase):
    def setUp(self):
        self.t=pd.Timestamp('2026-03-01 10:00:00')
        self.p=pd.DataFrame({'minus_1':[900,4000],'plus_1':[1000,5000],'minus_avg':[.1,.1],'plus_avg':[.11,.11]},
            index=[self.t-pd.Timedelta(seconds=23),self.t])

    def test_strictly_prior(self):
        buy=match(self.p,self.t,'buy')
        sell=match(self.p,self.t,'sell')
        self.assertEqual(buy['age_s'],23)
        self.assertTrue(buy['at_least_1000'])
        self.assertFalse(buy['inverted'])
        self.assertFalse(sell['at_least_1000'])
        self.assertEqual(sell['side_notional'],900)

    def test_no_forward_or_bad_row(self):
        self.assertFalse(match(self.p,self.t-pd.Timedelta(seconds=23),'buy'))
        self.p.iloc[1,1]=float('nan')
        self.assertFalse(match(self.p,self.t+pd.Timedelta(seconds=1),'buy'))

    def test_duplicate(self):
        with self.assertRaises(ValueError):
            match(pd.concat([self.p,self.p]),self.t,'buy')

    def test_legs(self):
        t=legs()
        self.assertEqual(len(t),124)
        self.assertEqual(set((t.scheduled-t.signal).dt.total_seconds()),{60,7260})
