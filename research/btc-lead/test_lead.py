import unittest
import numpy as np
import pandas as pd
import lead as l


class Tests(unittest.TestCase):
    def test_signal(self):
        x=[10]*21+[11,12,8,7,6]+[8]*4
        self.assertEqual(l.signals(x,20,25),[(21,1),(25,-1)])
        with self.assertRaises(ValueError):
            l.signals(x,20,26)

    def test_causality(self):
        p,v=l.inputs()
        a=l.universe(p,v,110)
        p.iloc[110:]=np.nan
        v.iloc[110:]=0
        pd.testing.assert_frame_equal(a,l.universe(p,v,110))
        self.assertFalse(set(a.index)&l.EXCLUDED)

    def test_barrier(self):
        x=np.array([[100,100],[89,111],[101,99],[105,95]])
        for side in [1,-1]:
            pnl,hit,_=l.payoff(x,side,10,False)
            self.assertEqual(hit.sum(),1)
            self.assertEqual(pnl[hit][0],-1)

    def test_gap(self):
        a,b,c=l.payoff([[1],[np.nan],[1],[2]],1,3,False)
        self.assertEqual((a[0],b[0],c[0]),(-1,False,True))

    def test_flat(self):
        for stress in [False,True]:
            pnl,_,_=l.payoff(np.ones((4,1)),1,5,stress)
            self.assertAlmostEqual(pnl[0],-.0031*5*(1+stress))

    def test_kelly(self):
        self.assertAlmostEqual(l.quarter([1,1,1,-1]*10),.125)
        self.assertEqual(l.quarter([1,-1]*15),0)
        with self.assertRaises(ValueError):
            l.quarter([1]*29)

    def test_equity(self):
        g=pd.DataFrame(dict(pnl=[-.5,.2,-1,2],hits=0,missing=0,legs=5))
        self.assertEqual(l.stats(g)['return_pct'],-100)
        self.assertAlmostEqual(l.stats(g.iloc[:2])['dd_pct'],50)

    def test_calendar(self):
        t,s=l.trials(*l.inputs())
        self.assertTrue((s.groupby('signal').symbol.nunique()==5).all())
        self.assertTrue(all((s.entry-s.signal).map(lambda d:d.days)==1))
        self.assertTrue(all((s.exit-s.entry).map(lambda d:d.days)==3))
        self.assertTrue((l.sizing(t).n==s.signal.nunique()-30).all())
