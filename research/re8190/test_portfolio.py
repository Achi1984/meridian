import unittest
import numpy as np
import pandas as pd
import portfolio as p


class Tests(unittest.TestCase):
    def test_self_financing(self):
        v = np.array([800.,100.,0.,0.])
        w = np.array([.25,.25,.25,0])
        x = p.solve(v,100,w,.0003,.35)
        self.assertAlmostEqual(x+3*.35+.0003*abs(w*x-v).sum(),1000.)
        self.assertEqual(p.solve(v,100,v/1000,.0003,.35),1000.)

    def test_entry(self):
        dates = pd.bdate_range('2018-01-02',periods=3)
        opening = np.array([[10.,1,1,1],[20.,1,1,1],[20.,1,1,1]])
        d = dates,opening,opening,np.zeros(3)
        plan = {0:np.array([1.,0,0,0])}
        first,_,n = p.simulate(d,plan,'base',1)
        later,_,_ = p.simulate(d,plan,'base',2)
        self.assertEqual(n,2)
        self.assertEqual(later.iloc[0],1000)
        self.assertAlmostEqual(first.iloc[1],later.iloc[1]*2)
        self.assertLess(later.iloc[-1],later.iloc[1])

    def test_core(self):
        np.testing.assert_allclose(p.core([True,False,False]),[1/3,.2,.2])

    def test_vol(self):
        x = np.arange(252)*.001
        np.testing.assert_allclose(p.inverse(np.column_stack([x,2*x,4*x])),[4/7,2/7,1/7])

    def test_steps(self):
        x = np.r_[np.full(200,100.),80.,np.full(12,120.)]
        i = list(range(200,213))
        self.assertEqual(p.levels(x,i,True)[:4],[.25,.5,.75,1.])
        self.assertEqual(p.levels(x,i,False),[.25]*12+[1.])

    def test_gate(self):
        px = pd.Series([10.,20.,10.])
        result,fees,peak = p.bitcoin(px,np.zeros(3),.001,[950.,500.,950.],True)
        self.assertAlmostEqual(peak,5)
        self.assertGreater(fees,0.)
        self.assertGreater(result.btc.iloc[-1],50.)

    def test_past_only(self):
        dates = pd.bdate_range('2013-01-01','2015-03-31')
        x = np.arange(len(dates))
        c = pd.DataFrame({s:100+np.sin(x/(i+1)) for i,s in enumerate(p.NAMES)},index=dates)
        before = p.plans(c,c.loc['2015':].index)
        c.loc['2015':] *= .5
        after = p.plans(c,c.loc['2015':].index)
        for k in before:
            np.testing.assert_array_equal(before[k][0],after[k][0])

    def test_month_end_risk(self):
        from common import overlay
        ix = pd.bdate_range('2013-01-01','2015-03-31')
        x = np.arange(len(ix))
        c = pd.DataFrame({s:100+10*np.sin(x/(i+1)) for i,s in enumerate(p.NAMES)},index=ix)
        dates = c.loc['2015':].index
        rates = pd.Series(0.,index=ix)
        w = {0:np.array([.5,.5,0.,0.])}
        base = overlay(c,c,rates,dates,w,1)
        feb = np.flatnonzero(dates.month==2)[0]
        self.assertIn(feb,base)
        c.loc['2015-02':] *= .5
        after = overlay(c,c,rates,dates,w,1)
        np.testing.assert_array_equal(base[feb],after[feb])
        self.assertLess(base[feb].sum(),1.)

    def test_passive_reference(self):
        a = pd.read_csv('results.csv')
        b = pd.read_csv('../re7680/results.csv')
        for s in a.query("model=='hold' and mode=='raw' and lag==1").itertuples():
            ref = b.query("asset=='TRIO' and model=='hold' and lag==1 and era==@s.era and cost==@s.cost").iloc[0]
            np.testing.assert_allclose([s.net,s.dd],[ref.net,ref.dd],atol=1e-6,rtol=0)
