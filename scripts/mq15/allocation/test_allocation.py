import unittest
from unittest.mock import patch
import numpy as np
import allocation as m

class TestAllocation(unittest.TestCase):
    def test_calendar(self):
        self.assertEqual(m.stamp(m.BEGIN),'2026-11-09')
        self.assertEqual(m.stamp(m.END-1),'2026-12-20')
        with patch.object(m,'LIMIT',m.T0):
            with self.assertRaises(ValueError):
                m.guard()

    def test_past_only(self):
        x=np.exp(np.random.default_rng(42).normal(size=(m.END,4)))
        w=m.weights(x,m.BEGIN)
        x[m.BEGIN:]=np.nan
        np.testing.assert_array_equal(w,m.weights(x,m.BEGIN))
        self.assertAlmostEqual(w.sum(),1.)
        self.assertTrue((w>0).all())

    def test_double_vol(self):
        v=np.random.default_rng(7).normal(size=m.END)
        w=m.weights(np.exp(np.stack([v,v*2],axis=1)),m.BEGIN)
        np.testing.assert_allclose(w,[2/3,1/3])

    def test_correlation(self):
        v=np.random.default_rng(7).normal(size=m.END)
        w=m.weights(np.exp(np.stack([v,v,-v],axis=1)),m.BEGIN)
        np.testing.assert_allclose(w,[2/7,2/7,3/7])

    def test_simultaneous(self):
        w=np.array([.5,.25,.25])
        a=m.size(w,np.ones(3,bool),np.array([700.,0.,0.]),1000.,.001)
        np.testing.assert_allclose(a,[0,150/1.001,150/1.001])

    def test_order_and_cash(self):
        # One entry, one blocked signal, immediate re-entry on exit, last signal expires.
        o=np.ones((m.END,1))
        rates=np.zeros_like(o)
        signals=np.zeros_like(o,dtype=bool)
        signals[[m.BEGIN,m.BEGIN+1,m.BEGIN+16,m.END-16]]=True
        rates[m.BEGIN]=.20  # never charged
        rates[m.BEGIN+16]=.01  # charged once
        first=1000/1.0007
        second=(1000-first*.0114)/1.0007
        summary,weeks,coins=m.replay(['X'],[o,o,rates,signals],np.ones((6,1)),'test',1)
        self.assertEqual(summary['closed'],2)
        self.assertAlmostEqual(summary['funding_paid'],first*.01,places=5)
        self.assertAlmostEqual(weeks[0],-first*.0114-second*.0014)
        self.assertAlmostEqual(weeks[0],coins.sum())

    def test_week_boundary(self):
        o=np.ones((m.END,1))
        rates=np.zeros_like(o)
        signals=np.zeros_like(o,dtype=bool)
        signals[m.BEGIN+m.WEEK-1]=True
        o[m.BEGIN+m.WEEK]=.90
        w=np.ones((6,1))
        w[1:]=0
        summary,weeks,_=m.replay(['X'],[o,o,rates,signals],w,'test',1)
        self.assertEqual(summary['closed'],1)
        self.assertLess(weeks[0],0)
        self.assertEqual(weeks[1],0)
        self.assertGreater(summary['dd_pct'],10)

if __name__=='__main__':
    unittest.main()
