import unittest
from math import comb
from power44 import minimum,run

class Planning(unittest.TestCase):
    def test_reference(self):
        rows=run()['scenarios']
        self.assertEqual([x['n'] for x in rows],[202,459,1841,246,559,2237,287,652,2609])
        self.assertEqual([x['critical_wins'] for x in rows],[126,267,995,154,326,1211,180,381,1414])
    def test_independent_explicit_sum(self):
        x=minimum(178,65,336)
        n,c=x['n'],x['critical_wins']
        for field,p in [('null_tail',10),('power',13)]:
            numerator=sum(comb(n,j)*p**j*(20-p)**(n-j) for j in range(c,n+1))
            self.assertEqual(x[field],numerator/20**n)
        self.assertIsNone(minimum(178,65,n-1))
    def test_frozen_ceiling(self):
        self.assertEqual(minimum(36582,65,336)['n'],332)
        self.assertIsNone(minimum(36583,65,336))
        self.assertIsNone(minimum(178,60,336))
    def test_invalid(self):
        for k,p in [(True,65),(0,60),(178,100),(178,65.0)]:
            with self.assertRaises(ValueError):minimum(k,p)
