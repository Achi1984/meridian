import unittest
from loss90 import join, trades, stats
import pandas as pd

class LossTest(unittest.TestCase):
    def test_incomplete(self):
        a=pd.DataFrame([dict(venue='X',coin='Y',day='2026-01-01')])
        with self.assertRaises(ValueError): join(a,a.iloc[0:0])
        with self.assertRaises(ValueError): join(a,pd.concat([a,a]))

    def test_reconcile(self):
        f=trades()
        for _,a in f.groupby(['venue','period']):
            r=stats(a)
            self.assertAlmostEqual(r['gross']+r['funding']-r['fees'],r['net'])
            self.assertAlmostEqual((a.net/a.amount).mean()*a.amount.sum(),r['matched'])
            self.assertAlmostEqual(sum(stats(g)['net'] for _,g in a.groupby('stop')),r['net'])

    def test_frozen_ledger(self):
        f=trades()
        a=f.query("venue=='Binance' and period=='2026'")
        self.assertEqual(len(a),15)
        self.assertAlmostEqual(a.net.sum(),-6.03522563069)
