import unittest
from walk import prior_bound,features,permit


class Chronology(unittest.TestCase):
    def test_minimum(self):
        self.assertIsNone(prior_bound([(j%8,-1) for j in range(29)]))
        self.assertIsNone(prior_bound([(j%7,-1) for j in range(30)]))
        self.assertEqual(prior_bound([(j%8,-1) for j in range(30)]),-1)
        self.assertGreater(prior_bound([(j%8,(-1)**j) for j in range(32)]),0)

    def test_inputs_before_entry_only(self):
        bars={k:[(1,1,1,1)]*99 for k in ('BTC','A','B')}
        bars['A'][96]=(1,2,1,2)
        q=[250000]*99
        orig=features(bars,q,97,'A')
        self.assertEqual(orig['score'],3)
        bars['BTC'][97]=(1,2,1,2)
        q[97]=0
        self.assertEqual(orig,features(bars,q,97,'A'))

    def test_veto_and_pause(self):
        x=dict(conflict=1,score=4)
        for k in ('veto','points','pause'):
            self.assertFalse(permit(k,x,set()))
        self.assertTrue(permit('base',x,{4}))
        x.update(conflict=0,score=1)
        self.assertFalse(permit('points',x,set()))
        self.assertTrue(permit('pause',x,{0}))
        self.assertFalse(permit('pause',x,{1}))
