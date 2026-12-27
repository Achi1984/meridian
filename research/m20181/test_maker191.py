from itertools import combinations
from statistics import mean
import unittest

from maker191 import bounds, classify


class Maker(unittest.TestCase):
    def test_limit(self):
        self.assertEqual(classify(1.,1.,.5),'skip')
        self.assertEqual(classify(1.1,1.,.5),'skip')
        self.assertEqual(classify(1.,2.,1.),'touch')
        self.assertEqual(classify(1.,2.,.99),'cross')
        self.assertEqual(classify(1.,2.,1.01),'above')

    def test_bad_input(self):
        for v in (0,-1,float('nan'),float('inf')):
            with self.assertRaises(ValueError):
                classify(v,2.,1.)
        with self.assertRaises(ValueError):
            classify(1.,2.,3.)

    def test_combinations(self):
        for values in ([],[-3],[2,-7,4,0,9],[-6,-2,7,9]):
            for k in range(len(values)+1):
                sums=[sum(group) for group in combinations(values,k)]
                self.assertEqual(bounds(values,k),(min(sums),mean(sums),max(sums)))

    def test_invalid_fills(self):
        for k in (-1,3,True,1.5):
            with self.assertRaises(ValueError):
                bounds([2,3],k)
        for v in (None,False,float('nan'),float('inf')):
            with self.assertRaises(ValueError):
                bounds([v],1)
