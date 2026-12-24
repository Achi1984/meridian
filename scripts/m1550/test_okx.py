import unittest
import pandas as pd
import numpy as np
from okx import choose

class Checks(unittest.TestCase):
    def test_strict_filter(self):
        for bad in [0,-1,None,np.nan,np.inf]:
            self.assertFalse(choose('oi',bad,'flat'))
        self.assertTrue(choose('both',.01,'flat'))
        self.assertFalse(choose('both',.01,'up'))
        self.assertTrue(choose('phase',None,'down'))
        self.assertFalse(choose('phase',1,None))

    def test_book(self):
        x=pd.read_csv('okx_features.csv')
        self.assertEqual(len(x),112)
        prior=pd.read_csv('../m1540/trades.csv').query("rule=='conditional'").set_index('coin')
        np.testing.assert_allclose(x.net,prior.loc[x.coin].net,atol=1e-7)
        self.assertTrue((x.day<'2026-11-26').all())
        self.assertFalse(x.coin.duplicated().any())
        self.assertTrue((x.oi_keep==(x.oi24>0)).all())
        self.assertTrue((x.both_keep==(x.oi_keep & x.phase_keep)).all())

    def test_years(self):
        cuts=pd.read_csv('okx_filters.csv')
        rank=pd.read_csv('okx_ranking.csv').set_index('rule')
        for rule,d in cuts.groupby('rule'):
            row=d[d.period=='all'].iloc[0]
            self.assertAlmostEqual(row.net,rank.loc[rule,'net'])
            self.assertAlmostEqual(row.delta,row.avoided-row.forgone)
            self.assertAlmostEqual(row.delta,d.loc[d.period!='all','delta'].sum())
            self.assertEqual(row.skipped,row.avoided_n+row.forgone_n)

    def test_stress(self):
        r=pd.read_csv('okx_runs.csv')
        self.assertEqual(len(r),42)
        self.assertFalse(r.duplicated(['rule','bp','slip','omit']).any())
        stress=r.query("omit==2025 and bp==14 and slip==50").set_index('rule')
        rank=pd.read_csv('okx_ranking.csv')
        np.testing.assert_allclose(rank.stress,stress.loc[rank.rule].ex5)
        self.assertTrue(rank.net.is_monotonic_decreasing)
