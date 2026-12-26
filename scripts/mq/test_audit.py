import unittest
import numpy as np
from audit import purge, weights, dsr, sr, cscv
from execution import gate, STOP

class Research(unittest.TestCase):
    def test_purge(self):
        np.testing.assert_array_equal(purge(np.array([0,0,1,1,0,0,0,1])),[1,0,0,0,0,1,0,0])
    def test_cutoff(self):
        gate(STOP-1)
        with self.assertRaises(ValueError):
            gate(STOP)
    def test_deflation(self):
        x=np.array([-2.,1,2,-1])
        self.assertAlmostEqual(dsr(x,3,0),.5)
        self.assertLess(dsr(x,100,.01),dsr(x,3,.01))
    def test_constant(self):
        with self.assertRaises(ValueError):
            sr(np.ones(5))
    def test_budget(self):
        x=np.random.default_rng(42).normal(size=(80,3))
        for w in weights(x).values():
            self.assertAlmostEqual(w.sum(),1)
            self.assertGreaterEqual(w.min(),0)
    def test_consistent_rank(self):
        x=np.tile(np.array([1.,-1]),80)[:,None]+[0.,1.,2.]
        self.assertEqual(cscv(x),0)
    def test_median_ties(self):
        x=np.tile(np.array([1.,-1]),80)[:,None]+[0.,0.,0.]
        self.assertEqual(cscv(x),1)
