import unittest
from run100 import warnings,minute,liquid,sample,SimpleNamespace,pd,np

class Checks(unittest.TestCase):
    def test_vote(self):
        self.assertEqual(warnings(1,2,1,1,0),'block')
        self.assertEqual(warnings(0,2,1,1,0),'pass')
        self.assertEqual(warnings(1,2,1,1,np.nan),'missing')

    def test_depth(self):
        self.assertTrue(liquid(SimpleNamespace(volume=1e7,depth=25000)))
        self.assertFalse(liquid(SimpleNamespace(volume=1e7,depth=np.nan)))

    def test_vwap(self):
        r=SimpleNamespace(day='2024-01-01',entry=100)
        t=1704067200000
        self.assertAlmostEqual(minute(r,[t,100,2,199]),50)
        self.assertTrue(np.isnan(minute(r,[t+60000,100,2,199])))
        self.assertTrue(np.isnan(minute(r,None)))

    def test_history(self):
        b=[[100,102,98,100]]*120
        f=[[h,8,.001,100] for h in range(0,121,8)]
        args=('X','2024-01-01',28,100,100,10)
        self.assertAlmostEqual(sample(*args,b,f)[2][-1],.015)
        self.assertIsNone(sample(*args,b[:-1],f))
        self.assertIsNone(sample(*args,b,f[:4]+f[5:]))

    def test_portfolios(self):
        s=pd.read_csv('summary.csv').set_index('rule')
        t=pd.read_csv('results.csv')
        self.assertEqual(len(t),78)
        self.assertFalse(t.duplicated(['rule','omit','bps','slip']).any())
        for rule,r in s.iterrows():
            if rule.startswith('common'):
                continue
            z=pd.read_csv(rule+'.csv')
            self.assertEqual(len(z),r.n)
            self.assertAlmostEqual(z.net.sum(),r.net,places=5)
            w=z.groupby(pd.to_datetime(z.day).dt.strftime('%G-%V')).net.sum()
            self.assertAlmostEqual(w.sum()-w.clip(lower=0).nlargest(5).sum(),r.ex5weeks,places=5)
        for rule,x in pd.read_csv('changes.csv').groupby('rule'):
            delta=x.set_index('kind').net
            self.assertAlmostEqual(s.loc[rule,'net']-s.loc['fixed','net'],delta.added-delta.removed,places=5)
