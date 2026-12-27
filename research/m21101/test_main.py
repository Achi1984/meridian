import unittest
import numpy as np
import pandas as pd
from timing import effects,leg
from risk import contributions,overlap,block


class TestTiming(unittest.TestCase):
    def test_paired(self):
        self.assertEqual(effects(list(range(8))),[4,2,1])

    def test_shift(self):
        p=pd.DataFrame([[2.,1,1,1],[4.,1,1,1],[4.,1,1,1],[4.,1,1,1]],
                       index=pd.date_range('2020-01-01',periods=4))
        plan={0:np.array([1.,0,0,0])}
        v,assets,fee,logs=leg(p,plan,1,1,400.)
        self.assertEqual(v[0],400)
        self.assertAlmostEqual(v[-1]+fee,400.)
        self.assertEqual(assets[-1].sum(),0)
        self.assertAlmostEqual(logs[0]['net_pct'],-fee/4)
        self.assertGreater(leg(p,plan,1,0,400.)[0][-1],790)

    def test_attribution(self):
        _,_,s=contributions([590,600,610],[380,400,410])
        self.assertAlmostEqual(s['core_dd'],1)
        self.assertAlmostEqual(s['sat_dd'],2)
        self.assertAlmostEqual(s['sat_share']+s['core_share'],100)
        with self.assertRaises(ValueError):
            contributions([600,600],[400,400])

    def test_same_asset(self):
        days=pd.date_range('2021-01-01',periods=2)
        x=overlap(days,np.full(2,600),np.full(2,400),
                  np.array([[30,0,0,0],[0,0,0,0]]),np.array([[200,0,0,0],[0,0,0,0]]))
        self.assertAlmostEqual(x['peak_pct'],23)
        self.assertEqual(x['both_days'],1)

    def test_bootstrap(self):
        np.testing.assert_allclose(block(np.full(7,.5)),[.5,.5])

    def test_no_phantom_fee(self):
        from verify import solve
        v=np.array([0.,100.,0.,0.])
        w=np.array([0.,1.,0.,0.])
        after,cash=solve(v,100,w,1,.35)
        np.testing.assert_array_equal(after,v)
        self.assertEqual(cash,0)
