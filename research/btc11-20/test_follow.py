import unittest
import numpy as np
import pandas as pd
from follow import states,entries,setup,ledger,score,size,long_test,report

class Checks(unittest.TestCase):
    def test_strict(self):
        x=pd.Series([10.]*21+[11,11,10,9,10],index=pd.date_range('2025-11-11',periods=26))
        self.assertEqual(states(x).tolist(),[0,1,1,1,-1,-1])

    def test_minimum_and_boundary(self):
        t=pd.date_range('2026-01-01',periods=33,freq='2h').to_numpy()
        w,n=size(np.ones(33)*.01,t,np.ones(33,bool))
        self.assertEqual(n[30],29)
        self.assertEqual(w[30],0)
        self.assertAlmostEqual(w[31],.125)

    def test_future(self):
        btc,bars,a,b=setup()
        ids=entries(bars,a,b)
        stop=ids[len(ids)//2]
        bars.iloc[stop:]=0
        self.assertEqual(entries(bars,a,stop),[i for i in ids if i<=stop])
        self.assertTrue((np.diff(ids)>=8).all())

    def test_filter(self):
        args=setup()
        d=ledger(*args)
        for t,state in zip(d.time,d.state):
            self.assertEqual(states(args[0][args[0].index<t]).iloc[-1],state)
        g=score(d)
        for _,h in g.groupby(['delay','bp']):
            tab=h.set_index('arm')
            self.assertAlmostEqual(tab.loc['all','pnl1000'],tab.loc['up','pnl1000']+tab.loc['skipped','pnl1000'])

    def test_exit(self):
        args=setup()
        b=args[1]
        d=ledger(*args)
        for lag in (0,30):
            np.testing.assert_equal(d['out'+str(lag)].values,b.open.loc[d.time+pd.Timedelta(minutes=120+lag)].values)
            self.assertTrue((d[f'r{lag}_14']<d[f'r{lag}_7']).all())

    def test_capped(self):
        from fragility import capped
        self.assertAlmostEqual(capped([.1,.1,-.3,.1]),990.)

    def test_long_only(self):
        t=long_test()
        self.assertTrue((t.side==1).all())
        self.assertEqual(len(t),t.date.nunique()*108)
        self.assertEqual(len(report(t).query("side=='both'")),18)
