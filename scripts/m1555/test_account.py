import unittest
import numpy as np
import pandas as pd
from types import SimpleNamespace
from run55 import account,select

class Checks(unittest.TestCase):
    def test_limit(self):
        def event(c,h):
            return SimpleNamespace(coin=c,age=7,day='2025-01-01'),h,np.zeros(3),dict(hour=2,net=0.)
        x=[event(c,0) for c in 'AABCDE']+[event('A',2)]
        z,skip,_=account(x,False,7,120)
        self.assertEqual(list(z.coin),list('ABCDA'))
        self.assertEqual([k[0] for k in skip],['A','E'])

    def test_volume_only_d7(self):
        for age in (7,30):
            r=SimpleNamespace(age=age,coin='X')
            self.assertEqual(select(r,'mix_filter',set()),age==30)
            self.assertTrue(select(r,'mix_filter',{'X'}))

    def test_stress(self):
        z=pd.read_csv('stress_trades.csv')
        self.assertFalse(z.day.str.startswith('2025').any())
        w=z.groupby(pd.to_datetime(z.day).dt.strftime('%G-%V')).net.sum()
        expected=pd.read_csv('summary.csv').query("scope=='main' and rule=='mix_filter'").stress.iloc[0]
        self.assertAlmostEqual(w.sum()-w.clip(lower=0).nlargest(5).sum(),expected,places=5)
        np.testing.assert_allclose(z.price+z.credit-z.fees,z.net,atol=3e-8)

    def test_ledgers(self):
        s=pd.read_csv('summary.csv')
        self.assertEqual(len(pd.read_csv('runs.csv')),126)
        for r in s.query("scope=='main'").itertuples():
            z=pd.read_csv('ledger_'+r.rule+'.csv')
            self.assertLessEqual(z.slots.max(),4)
            self.assertFalse(z.duplicated(['coin','age']).any())
            self.assertAlmostEqual(z.net.sum(),r.net,places=5)
        a=s[s.scope=='binance'].set_index('rule')
        b=s[s.scope=='okx'].set_index('rule')
        np.testing.assert_equal(a.n.values,b.n.values)
        self.assertAlmostEqual(s.query("rule=='H120'").net.iloc[0],s.query("scope=='main' and rule=='mix'").net.iloc[0])
