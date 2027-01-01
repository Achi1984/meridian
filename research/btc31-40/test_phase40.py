import unittest
import numpy as np
import pandas as pd
from phase40 import features,ledger,regime,kelly,summarize


class TestPhase(unittest.TestCase):
    def test_feature_clock(self):
        day=pd.date_range('2021-12-01',periods=35)
        prices=pd.Series(np.arange(100.,135.),day)
        times=pd.DatetimeIndex(['2022-01-01','2022-01-01 23:45'])
        before=features(prices,times)
        prices.loc['2022-01-01':]=9
        pd.testing.assert_frame_equal(before,features(prices,times))
        self.assertAlmostEqual(before.iloc[0].btc30,.30)
        self.assertAlmostEqual(before.iloc[1].vol30,before.iloc[0].vol30)

    def test_missing(self):
        s=pd.Series([1.,2.],pd.date_range('2021-12-30',periods=2))
        with self.assertRaises(ValueError):
            features(s,pd.DatetimeIndex(['2022-01-01']))

    def test_strict_regime(self):
        p=pd.Series([20]*21+[10,10,20,21,21],pd.date_range('2021-11-11',periods=26))
        self.assertEqual(regime(p,'2021-12-01').tolist(),[0,-1,-1,-1,1,1])

    def test_funding_and_filter(self):
        t=pd.date_range('2022-01-01',periods=152,freq='min')
        p=pd.Series(1.,t)
        rates=pd.Series([0.,.02,.04],t[[0,1,121]])
        flags=pd.Series([-1,1],pd.date_range('2021-12-31',periods=2))
        result=ledger(t[:1],flags,120,p,rates,p)
        self.assertEqual(result.state.iloc[0],-1)
        self.assertAlmostEqual(result.r1_7.iloc[0],-.0414)

    def test_strict_kelly(self):
        t=pd.date_range('2022-01-01',periods=33,freq='2h').to_numpy()
        w,n=kelly(t,np.ones(33)*.01,120)
        self.assertEqual(n,2)
        self.assertEqual(w[30],0.)
        self.assertAlmostEqual(w[31],.125)

    def test_allocation(self):
        d=pd.DataFrame(dict(time=pd.date_range('2022-01-01',periods=4,freq='31D'),
                            state=[1,-1,1,1],r1_7=[.01,.02,-.01,.01],r1_14=[.008,.018,-.012,.008],
                            btc30=[.02,-.02,.01,-.02],vol30=[.2]*4))
        r,p=summarize(d,2022)
        self.assertEqual(sum(a['n'] for a in p if a['bp']==7),4)
        self.assertEqual(r[1]['n'],3)
        self.assertAlmostEqual(r[1]['matched_pct'],100*((1+d.r1_7*.75).prod()-1))
