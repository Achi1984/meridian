import unittest
import numpy as np
import pandas as pd
import run101 as r
import austria as a


class Tests(unittest.TestCase):
    def test_splice(self):
        dates = pd.date_range('2026-11-28',periods=3)
        v = pd.Series([50.,100.],index=dates[:2])
        y = pd.Series([200.,220.],index=dates[1:])
        np.testing.assert_allclose(r.chain(v,y),[50,100,110])
        with self.assertRaises(ValueError):
            r.chain(v,y.iloc[1:])

    def test_no_current_close(self):
        x = pd.Series([100.]*199+[101.,99.])
        self.assertEqual(list(r.flags(x).tail(2)),[0,1])
        x.iloc[-1] = 10000.
        self.assertEqual(r.flags(x).iloc[-1],1)

    def test_risk(self):
        a = np.arange(252)*.001
        np.testing.assert_allclose(r.factors(a,2*a),[1,.5])
        with self.assertRaises(ValueError):
            r.factors(a,np.zeros(252))

    def test_cap(self):
        px = pd.Series([1.,10.,1.])
        eq,fees,peak = r.invest(px,[0.]*3,[950.,300.,950.],{0:1.},.001,1.)
        self.assertAlmostEqual(peak,5)
        self.assertGreater(fees,0.)
        self.assertGreater(eq.iloc[-1],1000.)

    def test_minimum(self):
        q = np.array([3,3,3])
        cash,f,g,n,k = a.rebalance(q,100.,np.full(3,100.),np.full(3,100.),
                                    np.array([.2,.3,.4]),1.,a.minimum(1.))
        self.assertEqual((cash,n,k),(100.,0,2))

    def test_costs(self):
        q = np.zeros(3,dtype=int)
        cash,f,g,n,k = a.rebalance(q,1000.,np.zeros(3),np.array([10.,30.,35.]),
                                     np.full(3,1/3),5.9,0.)
        self.assertTrue((q>0).all())
        self.assertGreaterEqual(cash,0.)
        self.assertEqual(n,3)

    def test_reports(self):
        x = pd.read_csv('reports.csv')
        self.assertEqual(x.report_id.nunique(),6)
        self.assertTrue((x.age_usd*.275>x.credit_usd).all())
        self.assertEqual(set(x.ticker),{'XNAS','SPYL'})
