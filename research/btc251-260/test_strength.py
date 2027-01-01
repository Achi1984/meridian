import unittest
from strength import features,pd

class Test(unittest.TestCase):
    def test_exclusion(self):
        x=[100+i%3 for i in range(101)]
        a=x.copy()
        a[-1]*=1.2
        y=features(a,x)
        self.assertAlmostEqual(y['beta'],1)
        self.assertAlmostEqual(y['residual'],.2*x[-1]/x[-5])
        with self.assertRaises(ValueError):
            features(x,[1]*101)

    def test_schedule(self):
        a=pd.read_csv('strength.csv')
        self.assertEqual(len(a),581)
        self.assertEqual(a.joint.sum(),106)
        self.assertTrue(a.buy.between(0,1).all())
        self.assertTrue(a.strong.eq(a.residual>0).all())
