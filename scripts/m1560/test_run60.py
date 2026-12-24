import unittest
import numpy as np
import pandas as pd
from run60 import alert,alternative

class Replay(unittest.TestCase):
    def test_strict_clock(self):
        bars=np.ones((120,4))*100
        bars[4,0]=105
        oi=np.ones(120)*100
        oi[4]=99
        self.assertEqual(alert(bars,oi,[(0,0),(14400000,1)]),(5,116))
        self.assertEqual(alert(bars,oi,[(0,1),(14400000,-1)])[0],120)
        oi[1]=np.nan
        self.assertEqual(alert(bars,oi,[(0,0)]),(120,115))

    def test_volume(self):
        self.assertTrue(alternative([1,2,3,1,3],7))
        self.assertFalse(alternative([2]*21+[1]*4+[3]*3,30))
        self.assertFalse(alternative([1]*27+[np.nan],30))

    def test_ledgers(self):
        for name in ['base','guard','alt7','alt_both']:
            z=pd.read_csv('ledger_'+name+'.csv')
            self.assertTrue((z.day<'2026-11-26').all() and z.slots.max()<=4)
            np.testing.assert_allclose(z.net,z.price+z.credit-z.fees,atol=3e-8)
        x=pd.read_csv('eligibility.csv')
        g=pd.read_csv('ledger_guard.csv').query("reason=='warning'")
        t=g.merge(x,on=['coin','day','age'],validate='one_to_one')
        self.assertEqual(len(t),len(g))
        self.assertTrue(((t.status=='different') & t.keep & (t.hour==t.fill_hour)).all())
        s=pd.read_csv('summary.csv').query("scope=='main'").set_index('rule')
        d=pd.read_csv('changes.csv').query("scope=='main'")
        self.assertAlmostEqual(d.delta.sum(),s.net.guard-s.net.base,6)
