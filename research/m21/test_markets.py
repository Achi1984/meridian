import unittest
import numpy as np
from markets import trade,signal,fees,dd,interval


class Accounting(unittest.TestCase):
    def test_roundtrip(self):
        before=np.zeros(4)
        after,cost=trade(before,1000,np.full(4,.25),1)
        self.assertAlmostEqual(sum(after)+cost,1000)
        self.assertAlmostEqual(cost,fees(after,before,1))
        self.assertEqual(fees(after,after,1),0)
        self.assertAlmostEqual(fees(after,before,2),2*cost)

    def test_lag(self):
        p=np.ones((25,4))
        p[23:]=20
        self.assertFalse(signal(p,24,2,1)[1].any())
        p[22,0]=1.01
        self.assertAlmostEqual(signal(p,24,2,1)[1][0],.25)
        self.assertFalse(signal(p,24,3,1)[1].any())
        with self.assertRaises(ValueError):
            signal(p,21,2,1)

    def test_dd(self):
        self.assertAlmostEqual(dd([1000,900,1200,900]),25)
        np.testing.assert_allclose(interval(np.zeros(4)),0)
