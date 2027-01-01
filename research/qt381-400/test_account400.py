import unittest
import pandas as pd
import numpy as np
from strength400 import residual,rank,COINS
from account400 import replay

class Tests(unittest.TestCase):
    def test_slope(self):
        b,a=residual([1,2,3],[3,5,7],.04,.10)
        self.assertAlmostEqual(b,2)
        self.assertAlmostEqual(a,.02)

    def test_bad(self):
        for x in ([1,1],[1,np.nan]):
            with self.assertRaises(ValueError):
                residual(x,[2,3],.1,.2)

    def test_future(self):
        t=pd.Timestamp('2026-03-01')
        idx=pd.date_range(t-pd.Timedelta(hours=24),periods=300,freq='5min')
        p=pd.DataFrame(np.random.default_rng(7).uniform(99,101,(300,7)),columns=COINS,index=idx)
        a=rank(p,t)
        p.loc[t+pd.Timedelta(minutes=20):]*=2
        pd.testing.assert_frame_equal(a,rank(p,t))

    def test_portfolio(self):
        ix=pd.date_range('2025-12-30',periods=50,freq='h',name='time')
        a=pd.DataFrame({'ret':[.1]*50},index=ix)
        _,r=replay(a)
        self.assertEqual(len(r),2)
        self.assertEqual(r[0]['margin'],10)
        self.assertEqual(r[0]['kelly'],1001)
        a.iloc[-1,0]=-1
        _,v=replay(a)
        self.assertEqual(r[-1]['margin'],v[-1]['margin'])

    def test_matched(self):
        a=pd.read_csv('accounts.csv')
        self.assertEqual(len(a),12)
        for f,n in [(0,147),(1,115)]:
            self.assertTrue((a[a.volume==f].n==n).all())
        self.assertAlmostEqual(a[(a['mode']=='btc')&(a.volume==0)&(a.bp==11)].fixed.item(),992.669548285)

    def test_fees(self):
        d=pd.read_csv('legs.csv')
        self.assertTrue((d.r11>=d.r22).all())
        self.assertFalse((d.r22<=-1).any())
