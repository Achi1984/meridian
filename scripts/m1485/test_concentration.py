import unittest

import pandas as pd

from concentration import analyze


class ConcentrationTest(unittest.TestCase):
    def setUp(self):
        dates = pd.date_range('2021-12-05', periods=7, freq='7D').strftime('%Y-%m-%d')
        self.x = pd.DataFrame(dict(day=dates, coin='A', age=30,
                                   long=[1, 2, 3, 4, 5, 6, -8], short=-1.,
                                   long2=[1, 2, 3, 4, 5, -12, -9], short2=-2.,
                                   momentum=1, breakout=0))

    def test_paired_and_flat(self):
        s, c = analyze(self.x)
        row = s.set_index('strategy').loc['long']
        self.assertEqual(row.net, 13)
        self.assertAlmostEqual(row.share_pct, 2000 / 21)
        self.assertEqual(row.ex5, -7)
        self.assertEqual(row.stress_ex5, -21)
        self.assertEqual(s.set_index('strategy').loc['breakout', 'trades'], 0)
        self.assertTrue(s.loc[s.strategy.isin(['short', 'breakout']), 'share_pct'].isna().all())
        pair = c[(c.strategy == 'long') & (c.reference == 'momentum')].iloc[0]
        self.assertGreater(pair.valid, 0)
        self.assertTrue((pair[['diff_pp', 'low95', 'high95', 'low99', 'high99']] == 0).all())
        self.assertEqual(c.valid.sum(), pair.valid)

    def test_utc_week_and_age(self):
        x = self.x.copy()
        x.loc[1, 'day'] = '2021-12-06'  # Monday after Sunday
        x.loc[2, 'day'] = '2021-12-12'  # Sunday of that same week
        x.loc[3, 'age'] = 14
        x.loc[4, 'breakout'] = -1
        s, _ = analyze(x)
        rows = s.set_index('strategy')
        self.assertEqual(rows.loc['long', 'active_weeks'], 5)
        self.assertEqual(rows.loc['long', 'net'], 9)
        self.assertEqual(rows.loc['breakout', 'net'], -1)

    def test_invalid(self):
        for col, value in [('day', '2026-12-01'), ('momentum', 2), ('long', float('nan'))]:
            x = self.x.copy()
            x.loc[0, col] = value
            with self.assertRaises(ValueError):
                analyze(x)
