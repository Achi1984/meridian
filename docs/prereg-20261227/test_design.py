import unittest
from design import plan,minimum,rejection,power
from fractions import Fraction
from math import comb

class Design(unittest.TestCase):
    def test_open(self):
        for k in (None,1,3024):
            self.assertEqual(plan(k),dict(state='BLOCKED_UNCOUNTED',authorized=False))

    def test_bad(self):
        for k in [True, 0, -1, 0.1]:
            with self.assertRaises(ValueError): minimum(k)

    def test_numbers(self):
        for k,n,w in [(1,69,42),(10,131,81),(100,188,117),(1000,246,154)]:
            v=plan(k,reconciled=True)
            self.assertEqual((v['n'],v['wins']),(n,w))
            self.assertFalse(v['authorized'])
            self.assertGreaterEqual(v['sign_power'],.8)
            self.assertLessEqual(20*k*sum(comb(n,i) for i in range(w,n+1)),2**n)
            self.assertGreater(20*k*sum(comb(n,i) for i in range(w-1,n+1)),2**n)
            self.assertGreaterEqual(v['draws'],200*k)
    def test_small(self):
        self.assertEqual(rejection(4,1),5)
        self.assertEqual(rejection(5,1),5)
        self.assertEqual(power(5,5),Fraction(13,20)**5)
    def test_infeasible(self):
        self.assertEqual(plan(10**120,reconciled=True)['state'],'INFEASIBLE')
