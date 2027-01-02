import unittest
from stress760 import risk,size,bootstrap
class Risk(unittest.TestCase):
    def test_peak(self):
        n,d=risk([100,-55,-55,0,-1])
        self.assertEqual(n,2)
        self.assertAlmostEqual(d,111/1100)
    def test_gain(self):
        self.assertEqual(risk([5,1,3]),(0,0))
    def test_minimum(self):
        self.assertEqual(size('cap',.15,.12),.12)
        self.assertEqual(size('cap',.01,.12),.01)
    def test_blocks(self):
        b=bootstrap([-1]*10)
        self.assertEqual(b['series95'],10)
        self.assertEqual(b['below'],1)
        self.assertAlmostEqual(b['dd95'],1)
    def test_short(self):
        with self.assertRaises(ValueError):
            bootstrap([1]*4)
