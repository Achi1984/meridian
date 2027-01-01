import unittest
import numpy as np
import pandas as pd
from speed import base, stats, sizes, capped, dd, reprice, analyze


class TestSpeed(unittest.TestCase):
    def test_strict_history(self):
        t=pd.date_range('2026-01-01',periods=33,freq='2h').to_numpy()
        x=np.ones(33)*.01
        before=sizes(t,x)
        self.assertEqual(before[30],0.)
        self.assertAlmostEqual(before[31],.125)
        x[30:]=-.6
        np.testing.assert_equal(before[:32],sizes(t,x)[:32])

    def test_clock_fees_and_funding(self):
        times=pd.date_range('2026-01-01',periods=125,freq='min')
        p=pd.Series(100.,times)
        p.iloc[121]=101
        f=pd.Series(0.,times)
        f.iloc[1:]=1
        f.iloc[121:]=1.05
        r=reprice(pd.DataFrame(dict(time=times[:1],state=[1])),p,f,1)
        self.assertAlmostEqual(r.r7.iloc[0],(1-.05-.0007*201)/100)

    def test_losses(self):
        t=pd.date_range('2026-01-01',periods=6,freq='3h').to_numpy()
        a=stats(np.array([-.10,-.1,0.,-.1,.5,-.05]),t)
        self.assertEqual(a['loss_streak'],2)
        self.assertAlmostEqual(a['dd'],27.1)

    def test_ceiling(self):
        path=capped([.2,-.3,.1],[1,1,1])
        np.testing.assert_allclose(path,[1000,1200,900,990])
        self.assertAlmostEqual(dd(path),25)

    def test_replay(self):
        s,m,log=analyze()
        self.assertEqual(len(log),6*62)
        self.assertEqual(len(m),132)
        self.assertEqual(len(s),24)
        self.assertEqual(log.groupby('time').delay.nunique().min(),6)
        for (_,bp),g in m.groupby(['delay','bp']):
            r=np.prod(1+g.pct/100)-1
            np.testing.assert_allclose((1+g.pct/100)*(1+g.excluded_pct/100),1+r)
