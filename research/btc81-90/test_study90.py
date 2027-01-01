import unittest
from study90 import confirm,exit_index,payoff,pd,np


class Test(unittest.TestCase):
    def test_strict(self):
        for price,buy in [(10,9),(11,5),(11,4)]:
            self.assertFalse(confirm(1,10,price,10,buy))
        self.assertTrue(confirm(-1,10,9,10,4))
        self.assertTrue(confirm(1,10,11,10,6))

    def test_flow(self):
        for buy in [11,-1,np.nan]:
            with self.assertRaises(ValueError):
                confirm(1,10,11,10,buy)

    def test_next(self):
        self.assertEqual(exit_index([0,.4,.2,.3,.9]),3)
        self.assertEqual(exit_index([0,-1,-2,-3]),3)
        self.assertEqual(exit_index([0,.1,.2,.1]),3)

    def test_exit_delay_and_funding(self):
        p=pd.DataFrame(dict(open=[10,12,10,11,13],volume=1))
        m=p.assign(low=p.open,high=p.open)
        a,b,_,_,early=payoff(1,11,p,m,pd.Series([.5,0,0,.01,0]))
        self.assertAlmostEqual(b,3*(1-.11-.0011*21)/10)
        self.assertTrue(early)
        self.assertGreater(a,b)

    def test_mark_precedes_exit(self):
        p=pd.DataFrame(dict(open=[10,12,10,11,13],volume=1))
        m=p.assign(low=[10,10,5,11,13],high=p.open)
        self.assertEqual(payoff(1,11,p,m,pd.Series([0]*5)),(-1.,-1.,1,1,0))
