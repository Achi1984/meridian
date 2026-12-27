import unittest
import numpy as np
from joint import share,target


class Monthly(unittest.TestCase):
    def size(self,rule,part=None,h=100,rho=None):
        return target(rule,1,600,400,h,part,rho)[1]

    def test_limit(self):
        self.assertEqual(self.size('cap'),.75)
        self.assertEqual(self.size('cap',h=450),0)
        self.assertEqual(self.size('cap',h=0),1)

    def test_window(self):
        for n in (0,19,20):
            self.assertIsNone(share(np.zeros(n),np.zeros(n)))
        x=np.arange(20)
        self.assertAlmostEqual(share(3*x,2*x),.4)

    def test_order(self):
        self.assertEqual(self.size('joint',.4),.75)
        self.assertEqual(self.size('joint',.401),.5)
        self.assertEqual(self.size('joint',.401,h=300),.25)
        self.assertEqual(self.size('share',None),1)

    def test_correlation(self):
        self.assertEqual(self.size('corr',rho=-1),.75)
        self.assertEqual(self.size('corr',rho=.75),.25)
        self.assertEqual(self.size('corr',rho=1,h=0),1)
        self.assertEqual(self.size('corr',rho=None),.75)

    def test_leverage(self):
        with self.assertRaises(ValueError):
            target('base',1.1,600,400,0,None,None)
