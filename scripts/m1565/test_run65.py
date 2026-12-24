import unittest
import pandas as pd
import numpy as np
from run65 import trailing,choose

class Replay(unittest.TestCase):
    def test_clock(self):
        events=[(-25,1,-1,1),(-24,8,.25,1),(-16,8,0,1),(-8,8,-.125,1),(0,1,-.5,1)]
        self.assertEqual(trailing(events),.125)
        self.assertTrue(np.isnan(trailing(events[-1:])))
        self.assertTrue(np.isnan(trailing(events[:2]+events[3:])))
        switch=[(h,1,0,1) for h in range(-24,-8)]+[(-8,4,0,1),(-4,4,0,1)]
        self.assertEqual(trailing(switch),0)
        self.assertTrue(np.isnan(trailing([(-1,1,np.nan,1)])))

    def test_filter(self):
        for p in ['down','flat','up']:
            self.assertEqual(choose(30,True,p),(True,True))
            self.assertEqual(choose(7,False,p),(False,False))
            self.assertEqual(choose(7,True,p),(p=='flat',False))

    def test_accounting(self):
        summary=pd.read_csv('summary.csv')
        self.assertEqual(len(summary),11)
        for r in summary.itertuples():
            z=pd.read_csv(r.scope+'_'+r.rule+'.csv')
            self.assertEqual(r.n,len(z))
            self.assertTrue((z.day<'2026-11-26').all() and z.slots.max()<=4)
            np.testing.assert_allclose(z.net,z.price+z.credit-z.fees,atol=3e-8)
            self.assertAlmostEqual(r.net,z.net.sum(),5)
            self.assertAlmostEqual(r.ex20trades,r.net-z.net.clip(lower=0).nlargest(20).sum(),5)
            if r.rule in ('guard30','d30'):self.assertTrue((z.age==30).all())

    def test_executed(self):
        d=pd.read_csv('decisions.csv')
        for rule in ['fund','phase']:
            z=pd.read_csv('main_'+rule+'.csv')
            t=z.merge(d,on=['coin','day','age'],validate='one_to_one')
            self.assertEqual(len(z),len(t))
            self.assertTrue(t[rule].all())
            if rule=='fund':self.assertTrue((t.rate>=0).all())
            else:self.assertTrue((t[t.age==7].btc=='flat').all())
