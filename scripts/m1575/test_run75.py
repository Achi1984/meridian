import unittest
from types import SimpleNamespace
import numpy as np
import pandas as pd
from run75 import trailing,trade,RULES

class Replay(unittest.TestCase):
    def test_following_open(self):
        for s in (-1,1):
            bars=np.full((120,4),100.)
            bars[:14,1]=100.5
            bars[:14,2]=99.5
            bars[14]=100+10*s
            bars[15:]=100+6*s
            self.assertEqual(trailing(bars,s),16)
            bars[15,1:]=[200,1,1]
            self.assertEqual(trailing(bars,s),16)

    def test_tranches(self):
        for s in (-1,1):
            bars=np.full((120,4),100.)
            bars[1]=100+10*s
            bars[2]=100+20*s
            bars[3:]=100+30*s
            row=(SimpleNamespace(entry=100.,exit=100+30*s),bars,np.zeros(121),None,0)
            x=SimpleNamespace(side=s,guard=120,bucket='deep')
            _,_,curve,m=trade(row,x,'thirds',7,0)
            self.assertEqual(m['parts'],2)
            self.assertAlmostEqual(m['price'],250*.80/3)
            self.assertAlmostEqual(curve[-1],m['net'])
            bars[2]=100-15*s
            *_,m=trade(row,x,'thirds',7,0)
            self.assertEqual((m['reason'],m['parts']),('stop',0))

    def test_ledgers(self):
        for scope in ('all','deep'):
            for rule in RULES:
                z=pd.read_csv(scope+'_'+rule+'.csv')
                self.assertTrue((z.day<'2026-11-26').all() and z.slots.max()<=4)
                np.testing.assert_allclose(z.net,z.price+z.credit-z.fees,atol=3e-8)
                if scope=='deep':self.assertTrue((z.bucket=='deep').all())
                if rule.startswith('only'):
                    self.assertTrue((z[z.parts>0].side==(1 if rule=='only_long' else -1)).all())
                if rule=='atr':
                    x=z.query("reason=='atr'").merge(pd.read_csv('signals.csv'),on=['day','coin','age'],validate='one_to_one')
                    self.assertTrue(((x.hour==x.atr)&(x.atr<x.guard)).all())

    def test_isolation(self):
        def read(k):
            return pd.read_csv('all_'+k+'.csv').set_index(['coin','day','age']).net
        np.testing.assert_allclose(read('thirds')+read('switch'),read('only_short')+read('only_long'),atol=3e-8)
