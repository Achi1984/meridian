import unittest
import pandas as pd
from switch import stats, groups, HOLD


class SwitchTests(unittest.TestCase):
    def test_calendar(self):
        dates=pd.date_range('2025-01-01',periods=6,freq='7D')
        a=pd.DataFrame(dict(day=dates[:3],net=[1,2,3],double=[1,2,3]))
        b=pd.DataFrame(dict(day=dates[3:],net=[4,5,6],double=[4,5,6]))
        self.assertEqual(stats([a,b])['stress'],1)

    def test_cut(self):
        d=pd.Series(pd.to_datetime(['2023-12-27','2024-01-01']))
        g=dict(groups(d,d+HOLD,pd.Series(['up','down'])))
        self.assertEqual(g['early'].sum(),0)
        self.assertEqual(g['late'].sum(),1)

    def test_ledger(self):
        pairs=pd.read_csv('switch_pairs.csv').set_index('group')
        legs=pd.read_csv('switch_legs.csv')
        full=pairs.loc['full']
        self.assertEqual(full.n,pairs.loc[['up','down','flat'],'n'].sum())
        v=legs[(legs.group=='full')&(legs['sample']=='paired')].set_index(['age','side'])
        self.assertAlmostEqual(full.net,v.loc[60,'short'].net+v.loc[90,'long'].net,places=5)
        self.assertAlmostEqual(full.twice_short,v.loc[60,'short'].net+v.loc[90,'short'].net,places=5)
        self.assertAlmostEqual(full.delta,full.double-full.twice_double,places=5)
