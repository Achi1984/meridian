import unittest
from correlation import pd,corr

class Test(unittest.TestCase):
    def test_scale(self):
        a=[10+i%3 for i in range(97)]
        self.assertAlmostEqual(corr(a,[2*x for x in a]),1)
        with self.assertRaises(ValueError):
            corr(a,[10]*97)
        with self.assertRaises(ValueError):
            corr(a,a[:-1])

    def test_limits(self):
        d=pd.read_csv('rho.csv')
        self.assertTrue(d.budget.between(.5,1).all())
        self.assertEqual(len(d),d.start.nunique())
        self.assertEqual(d.joint.sum(),53)
