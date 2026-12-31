import unittest
import numpy as np
import pandas as pd
import review as r
from itertools import combinations

class TestReview(unittest.TestCase):
    def setUp(self):
        self.x=r.read('weeks').pivot(index='entry',columns='model',values='net')[r.MODELS]
    def test_splits(self):
        a=r.stability(self.x)
        self.assertEqual(len(set(a.train)),70)
        self.assertEqual(a.flip.sum(),48)
        np.testing.assert_allclose(a.train_delta,a.test_delta[::-1])
    def test_no_rank_difference(self):
        with self.assertRaises(ValueError):r.stability(self.x.assign(raw=self.x.residual))
    def test_direction(self):
        stats=r.direction_test(r.read('ledger'),self.x)
        self.assertEqual(stats['at_least_observed'],1082)
        self.assertEqual(stats['losses'],6827)
    def test_costs(self):
        bad=r.read('ledger')
        bad.loc[0,'cash']+=1
        with self.assertRaises(AssertionError):r.direction_test(bad,self.x)
    def test_forward(self):
        f=pd.DataFrame([[.01,-.01],[.02,-.02]],index=pd.date_range('2027-01-05',periods=2,freq='7D',tz='UTC'),columns=r.MODELS)
        np.testing.assert_allclose(r.forward(f,'2027-01-19T00:00Z').iloc[-1],[1030.2,970.2])
        for bad in [f.iloc[1:],f.iloc[:1],self.x,f.assign(raw=np.nan),f.iloc[::-1]]:
            with self.assertRaises(ValueError):r.forward(bad,'2027-01-19T00:00Z')
        with self.assertRaises(ValueError):r.forward(f,'2027-01-18T23:59Z')
    def test_dsr_scenarios(self):
        a=[r.dsr(self.x.residual,.045,n) for n in (2,10,100,1000)]
        self.assertTrue(np.all(np.diff(a)<0))
        with self.assertRaises(ValueError):r.dsr(self.x.raw,0,10)
    def test_degenerate(self):
        for v in ([1],[1,1],[1,np.inf]):
            with self.assertRaises(ValueError):r.sr(v)
    def test_pinned_forward(self):
        from forward import PIN,curve
        rows=pd.DataFrame([['2027-01-05T00:00:00Z',PIN,.1,-.1]],columns=['entry','rules','residual','raw'])
        out=curve(rows,'2027-01-12T00:00:00Z')
        self.assertEqual(out.index[0],pd.Timestamp('2027-01-12T00:00Z'))
        for invalid in [rows.assign(rules='other'),rows.assign(entry='2027-01-05')]:
            with self.assertRaises(ValueError):curve(invalid,'2027-01-12T00:00Z')
