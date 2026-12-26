import unittest
from itertools import permutations
from attribution130 import effects
from math import prod


class Attribution(unittest.TestCase):
    def test_orders(self):
        for x,y in [((.2,.3,-5),(.1,.6,6)),((.9,.4,4),(.1,.4,4))]:
            expected=[0.,0.,0.]
            for order in permutations(range(3)):
                old=list(x)
                for k in order:
                    before=prod(old)
                    old[k]=y[k]
                    expected[k]+=(prod(old)-before)/6
            result=effects(x,y)
            for a,b in zip(expected,result):
                self.assertAlmostEqual(a,b)
            self.assertAlmostEqual(sum(result),prod(y)-prod(x))

    def test_absence(self):
        self.assertEqual(effects((.2,.5,-5),(.8,0,None)),(0,0,0,.5))
        self.assertEqual(effects((.2,0,None),(.8,0,None)),(0,0,0,0))
