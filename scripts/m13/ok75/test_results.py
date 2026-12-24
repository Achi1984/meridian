import unittest
import pandas as pd
import numpy as np
from analysis75 import depth
from replay75 import ROOT

class Audit(unittest.TestCase):
    def test_book(self):
        q=depth()
        self.assertEqual(len(q),734)
        self.assertEqual(q.ask.notna().sum(),179)
        self.assertEqual(q.ask1.notna().sum(),511)
        self.assertTrue(q.age_sec.dropna().between(0,300,inclusive='right').all())

    def test_control(self):
        prior=pd.read_csv(ROOT/'ok70/results.csv')
        cur=pd.read_csv('results.csv')
        for r in prior[prior['mode']=='both'].itertuples():
            s=cur[(cur['mode']=='instant')&(cur.bp==r.bp)&(cur.venue==r.venue)].iloc[0]
            np.testing.assert_allclose([r.n,r.net,r.ex5],[s.n,s.net,s.ex5],rtol=0,atol=1e-6)
        self.assertEqual(len(cur),20)
        self.assertFalse(cur.approved.any())
        self.assertEqual(len(pd.read_csv('family.csv')),120)
