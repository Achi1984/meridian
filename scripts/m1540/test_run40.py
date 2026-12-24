import unittest
import pandas as pd
import numpy as np
from match40 import pair,exact

class Audit(unittest.TestCase):
    def test_missing_is_not_zero(self):
        t=pd.Timestamp('2025-01-03',tz='UTC')
        a=t-pd.Timedelta(hours=1)
        data={('x',a):[[a.value//10**6,a.value,'BUY']]}
        self.assertEqual(pair(data,'x',t,3)['hours'],0)
        data['x',a-pd.Timedelta(hours=3)]=[]
        self.assertEqual(pair(data,'x',t,3)['delta'],1)
        data['x',a][0][1]=t.value
        self.assertEqual(pair(data,'x',t,3)['delta'],0)

    def test_sign(self):
        self.assertEqual(exact([1,1,1,0,1,1]),.0625)
        self.assertIsNone(exact([0]))

    def test_accounts(self):
        z=pd.read_csv('trades.csv')
        self.assertLessEqual(z.slots.max(),4)
        self.assertTrue((z.offset+z.hour<=120).all())
        np.testing.assert_allclose(z.price+z.credit-z.fees,z.net,atol=3e-8)
        b=z[z.offset==0].pivot(index='coin',columns='rule',values='net')
        a=pd.read_csv('../m1535/attribution.csv').set_index('coin').loc[b.index]
        np.testing.assert_allclose(b.hold,a.net,atol=1e-7)
        np.testing.assert_allclose(b.always,a.net+a.delta,atol=1e-7)
        np.testing.assert_allclose(b.conditional,np.where(a.bucket=='same',b.hold,b.always))
        np.testing.assert_allclose(b.reentry,b.conditional)
        extra=z[z.offset>0]
        self.assertFalse(extra.coin.duplicated().any())
        self.assertTrue((extra.rule=='reentry').all())

    def test_annual(self):
        y=pd.read_csv('annual.csv').groupby('rule').net.sum()
        np.testing.assert_allclose(y,pd.read_csv('summary.csv').set_index('rule').sort_index().net,atol=1e-6)
