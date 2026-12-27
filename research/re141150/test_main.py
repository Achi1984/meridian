import unittest
import pandas as pd
import numpy as np
import replay as r


class Reserves(unittest.TestCase):
    def test_income(self):
        self.assertAlmostEqual(r.income(1000,4,365,'RE141'),40)
        self.assertAlmostEqual(r.income(1000,4,365,'RE134'),35)
        self.assertEqual(r.income(1000,4,365,'no_interest'),0)
        self.assertEqual(r.income(1000,-1,365,'RE141'),0)

    def test_weights(self):
        for q in [.25,.5,.75]:
            self.assertAlmostEqual(r.weights(q,'RE142').sum(),1.)
            self.assertAlmostEqual(r.weights(q,'RE143').sum(),(1+q)/2)
            self.assertAlmostEqual(r.weights(q,'RE143')[2],q/3+(1-q)/2)

    def test_no_future(self):
        q = np.array([1.,.25,.75,.75])
        np.testing.assert_allclose(r.matched(q,[.75,.25,.5,.5]),[1.,.25,.625,.75-.5/3])
        a,b = r.matched(q,[.75,.25,.75,.75]),r.matched(q,[.75,.25,.5,.75])
        np.testing.assert_array_equal(a[:3],b[:3])

    def test_vol(self):
        self.assertEqual(r.scale(.75,np.zeros(63)),.75)
        self.assertLess(r.scale(1,np.linspace(-.04,.04,63)),1)
        with self.assertRaises(ValueError):
            r.scale(1,np.zeros(62))

    def test_savings(self):
        x = pd.read_csv('savings.csv')
        self.assertTrue(x.groupby('era').paid.nunique().eq(1).all())
        np.testing.assert_allclose(x.profit,x.final-x.paid,atol=1e-6)
        prior = pd.read_csv('../re131140/savings.csv')
        comp = x.merge(prior,on=r.KEY.split())
        self.assertEqual(len(comp),32)
        np.testing.assert_allclose(comp.final_x,comp.final_y,rtol=0,atol=1e-6)

    def test_pairing(self):
        d = pd.read_csv('europe.csv')
        self.assertEqual(len(d),16)
        self.assertTrue(d.groupby(['era','cost','lag']).sessions.nunique().eq(1).all())

    def test_lock(self):
        from unittest.mock import patch
        with patch.object(r.old.r,'END','2027-01-01'):
            with self.assertRaisesRegex(ValueError,'locked'):
                r.run()

    def test_rank(self):
        x = pd.read_csv('combined.csv')
        self.assertEqual(len(x),51)
        self.assertTrue(x.cases.eq(8).all() and x.model.is_unique)
        self.assertNotIn('no_interest',x.model.values)
        self.assertEqual(len(pd.read_csv('scores.csv')),104)
