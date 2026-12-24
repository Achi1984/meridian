import unittest
import pandas as pd
import numpy as np
from ages import classify,AGES,compare

class Audit(unittest.TestCase):
    def test_bounds(self):
        self.assertEqual([classify('2',x) for x in ('0.99','1','2','3')],[0,1,2,3])

    def test_ledgers(self):
        t=pd.read_csv('age_summary.csv')
        self.assertEqual(len(pd.read_csv('age_runs.csv')),120)
        for r in t.itertuples():
            fn='ledger_'+r.scope+('_short' if r.side==-1 else '_long')+'.csv'
            v=pd.read_csv(fn)['D'+str(r.age)]
            self.assertEqual(v.count(),r.n)
            self.assertEqual(r.n+r.skipped+r.cash,r.eligible)
            self.assertAlmostEqual(v.sum(),r.net,places=5)
        for name in ('all','matched'):
            x=pd.read_csv('bands_'+name+'.csv').groupby(['side','age']).n.sum()
            a=t[t.scope==name].set_index(['side','age']).eligible
            np.testing.assert_array_equal(x,a.sort_index())

    def test_outlier(self):
        x=pd.concat([pd.read_csv(p) for p in __import__('pathlib').Path('../m1485').glob('panel????.csv')])
        a=x.query("coin=='COAIUSDT' and age==7").iloc[0]
        ratio=a['exit']/a.entry
        pnl=250*(ratio-1-a.paid/100-.0007*(1+ratio))
        self.assertAlmostEqual(pd.read_csv('ledger_all_long.csv').set_index('coin').loc['COAIUSDT','D7'],pnl,places=5)

    def test_null(self):
        z=pd.DataFrame({'day':['2025-01-08'],'net':[5.]})
        self.assertEqual(compare(z,z),dict(low=0,high=0,delta_week=0))
