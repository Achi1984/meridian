import unittest
from attribution import permits, research, attribute
from test_sweep import setup
from lab import COST
from sweep import run

class CostTest(unittest.TestCase):
    def test_mask_is_causal(self):
        bars=setup()
        before=permits(bars[:17],COST)
        bars[-1]['open']=50
        self.assertEqual(before,permits(bars,COST))
        self.assertTrue(list(before.values())[0])

    def test_small_distance_blocked(self):
        bars=setup()
        for b in bars:
            b.update(low=99.99,high=100.1)
        bars[16]['low']=99.97
        result,trial=research(bars,dict(COST,funding={}))
        self.assertEqual(result['control_open'],1)
        self.assertFalse(result['filtered_open'])
        self.assertEqual(trial['rejected']['veto'],1)

    def test_reconciles(self):
        bars=setup()
        bars[-1]['high']=108
        for variant in ['LS02','LS05']:
            t=run(bars,variant,dict(COST,funding={}))['trades'][0]
            a=attribute([t],COST)['all']
            self.assertAlmostEqual(a['net'],t['net'])
            self.assertGreater(a['slippage'],0)
            with self.assertRaises(ValueError):
                attribute([dict(t,net=0)],COST)
