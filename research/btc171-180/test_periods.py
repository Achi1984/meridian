import pandas as pd
import unittest

class Periods(unittest.TestCase):
    def setUp(self):
        self.a=pd.read_csv('signals.csv',parse_dates=['start'])

    def test_calendar(self):
        z=self.a.query('cost==1')
        self.assertEqual(list(z.groupby(z.start.dt.year).size()),[154,207,159])
        self.assertTrue(z.start.diff().dropna().ge(pd.Timedelta('120min')).all())
        self.assertFalse(z.start.eq('2025-01-14 15:01:00').any())

    def test_replica(self):
        old=pd.read_csv('../btc151-160/ledger.csv',parse_dates=['start']).query('early==0')
        new=self.a[self.a.start.dt.year==2026].reset_index(drop=True)
        for col in ['start','state','maker','taker','limit']:
            pd.testing.assert_series_equal(old[col].reset_index(drop=True),new[col],atol=1e-8)

    def test_months(self):
        z=pd.read_csv('months.csv').merge(pd.read_csv('totals.csv'),on=['year','cost','regime'])
        self.assertEqual(len(z),132)
        self.assertLess((z.maker_x+z.without-z.maker_y).abs().max(),1e-7)

    def test_stress(self):
        w=self.a.pivot(index='start',columns='cost',values='maker')
        self.assertTrue((w[2]<=w[1]).all())
