import unittest
from unittest.mock import patch

import pandas as pd
import year60


class Annual(unittest.TestCase):
    def setUp(self):
        self.z = pd.DataFrame([
            ('A','2025-01-03',7,120,10.,11.,1.,2.),
            ('A','2025-01-26',30,1,-2.,0.,-1.,1.),
            ('B','2025-09-01',7,120,7.,8.,0.,1.),
            ('C','2026-08-31',7,0,-1.,0.,0.,1.),
        ], columns='coin day age hour net price credit fees'.split())
        self.panel = self.z[['coin','day','age']].assign(phase=['up','flat','up','down'])

    def test_calendar_and_totals(self):
        with patch.object(year60, '_phases', return_value=self.panel), patch.object(pd.DataFrame,'to_csv') as save:
            summary, change = year60.analyze(self.z)
            self.assertEqual(save.call_count, 2)
        totals = summary.query("period=='jan_aug' and age=='all' and phase=='all'").set_index('year')
        self.assertEqual(totals.loc[2025,'n'],2)
        self.assertEqual(totals.loc[2025,'win_pct'],50)
        self.assertEqual(totals.loc[2025,'avg_loss'],-2.)
        self.assertEqual(totals.loc[2026,'stops'],1)
        self.assertTrue(pd.isna(totals.loc[2026,'avg_gain']))
        self.assertEqual(change.delta.tolist(),[-16.,-9.])
        self.assertEqual(change.count_effect.tolist(),[-10.,-4.])
        self.assertEqual(change.per_trade_effect.tolist(),[-6.,-5.])

    def test_unknown_phase(self):
        with patch.object(year60, '_phases', return_value=self.panel.iloc[1:]):
            with self.assertRaises(ValueError):
                year60.analyze(self.z)

    def test_cutoff(self):
        self.z.loc[3,'day']='2026-11-26'
        with self.assertRaises(ValueError):
            year60.analyze(self.z)

    def test_cost_sign(self):
        self.z.loc[0,'fees']=-2.
        with self.assertRaises(AssertionError):
            year60.analyze(self.z)
