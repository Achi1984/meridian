import unittest
import pandas as pd
import numpy as np
from prepare import classify
from sources import get
from shorts import settle

class Audit(unittest.TestCase):
    def test_limit(self):
        with self.assertRaises(ValueError):
            get('fund','BTC','2027-01')

    def test_half_and_volume(self):
        self.assertEqual(classify([100,101,104,103,102],[1,1,1,1,1]),(True,False,False))
        self.assertEqual(classify([100,101,104,102,103],[1,1,1,1,2]),(False,True,True))

    def test_boundary(self):
        a,b=1000000,4600000
        self.assertEqual(settle(a,b,[(a,.01,100),(b,-.01,100)]),(1,-1,1))
        self.assertEqual(settle(a,b,[(a+70000,-.01,100)]),(-1,-1,1))
        self.assertEqual(settle(a,b,[(a-1,-.01,100)]),(0,-1,0))

    def test_long(self):
        a=pd.read_csv('events.csv')
        self.assertEqual(len(a),3135)
        self.assertEqual(a.failed.sum(),56)
        np.testing.assert_allclose(a.net,a['first']+a.second-a.cost,atol=1e-10)
        self.assertTrue((a.loss==(a.price_loss|a.flipped)).all())

    def test_short(self):
        j=pd.read_csv('journal.csv',parse_dates=['exit','entry','signal'])
        scores=pd.read_csv('scores.csv')
        self.assertEqual(len(j),18810)
        self.assertLess(j.exit.max(),pd.Timestamp('2026-12-01'))
        self.assertTrue(((j.exit-j.entry)==pd.Timedelta(hours=1)).all())
        self.assertTrue(((j.entry-j.signal)==pd.to_timedelta(j.delay,unit='min')).all())
        self.assertTrue((scores.adverse<=scores.net+1e-7).all())
        for r in scores[scores.coin=='Mix'].itertuples():
            part=j[(j.era==r.era)&(j.group==r.group)&(j.bp==r.bp)&(j.delay==r.delay)]
            self.assertEqual(len(part),r.n)
            self.assertAlmostEqual((part.gross-part.cost+part.funding).sum(),r.net,6)
            week=part.groupby(part.exit.dt.to_period('W-SUN')).net.sum()
            for v,value in [(week,r.no5weeks),(part.net,r.no5)]:
                self.assertAlmostEqual(v.sum()-v.clip(lower=0).nlargest(5).sum(),value,6)
