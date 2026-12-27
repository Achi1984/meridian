import unittest
import numpy as np
from trend51 import signal,decision
from portfolio71 import settle,weights,summary
import pandas as pd


class TestTrend(unittest.TestCase):
    def test_flat(self):
        s=signal(np.ones((21,4)))
        for k in ('efficiency','vol','strength','movement'):
            self.assertFalse(s[k].any())
        for model in ('efficiency','budget'):
            self.assertFalse(weights(s,model).any())

    def test_direction(self):
        a=np.arange(1.,22.)
        p=np.column_stack([a,a[::-1],np.where(a%2,1.,2.),a])
        s=signal(p)
        np.testing.assert_allclose(s['efficiency'],[1,-1,0,1],atol=1e-14)
        np.testing.assert_array_equal(weights(s,'strength'),[1,0,0,0])
        np.testing.assert_array_equal(weights(s,'efficiency'),[1,0,0,0])

    def test_lag(self):
        p=np.ones((25,4))
        p[23:]=20.
        self.assertFalse(decision(p,24,2)['strength'].any())
        p[22,1]=1.05
        self.assertEqual(decision(p,24,2)['strength'].argmax(),1)
        self.assertFalse(decision(p,24,3)['strength'].any())
        with self.assertRaises(ValueError):
            decision(p,21,3)

    def test_invalid(self):
        for x in (0,float('inf'),float('nan')):
            p=np.ones((21,4))
            p[0,1]=x
            with self.assertRaises(ValueError):
                signal(p)

    def test_budget(self):
        for v,expect in [(0,0),(.05,1),(.2,.5),(np.nan,0)]:
            s={'efficiency':np.array([.1,.2,.2,0]),'vol':np.array([.2,v,.2,.2])}
            np.testing.assert_array_equal(weights(s,'budget'),[0,expect,0,0])

    def test_self_finance(self):
        a,cost_cash,fee=settle(np.array([100.,0.,0.,0.]),300,np.array([0.,.5,0.,0.]),2)
        self.assertAlmostEqual(a.sum()+cost_cash+fee,400.)
        self.assertAlmostEqual(fee,2*(.1+.35+.0003*a[1]))
        self.assertAlmostEqual(cost_cash,a[1])
        with self.assertRaises(ValueError):
            settle(a,0,np.ones(4),1)

    def test_stress(self):
        x=pd.Series([980.,1000.,1010.,1020.,1050.,1060.,1065.],index=pd.date_range('2020-01-01',periods=7,freq='MS'))
        m=summary(x,x)
        self.assertAlmostEqual(m['ex5'],-15.)
        self.assertAlmostEqual(m['dd_pct'],2)
