"""Offline checks for #2250. No orders or calls to cubrik."""
from fractions import Fraction as F
import unittest

def cap(balance, price, units, step, minimum):
    if any(type(x) not in (int,str) for x in (balance, price, units, step, minimum)):
        raise ValueError('missing or ambiguous quantities')
    b,p,u,s,m=map(F,(balance,price,units,step,minimum))
    if min(b,p,u,s,m)<=0:
        raise ValueError('nonpositive quantity')
    n=min(40000,b*F(2,5))
    lots=(n//(p*u*s))*s
    if lots<m:
        return F(0)
    if lots*p*u>n or lots*p*u*F(15,1000)>b*F(6,1000):
        raise ValueError('blocked')
    return lots

class Gold(unittest.TestCase):
    def test_rounding(self):
        self.assertEqual(cap(100000,'3644.98',100,'.01','.01'),F(1,10))
        self.assertEqual(cap(200000,4000,100,'.01','.01'),F(1,10))
        self.assertEqual(cap(50000,4000,100,'.01','.01'),F(1,20))
        self.assertEqual(cap(900,4000,100,'.01','.01'),0)
    def test_unknown(self):
        for v in (None,False,0,'NaN',-1,0.1):
            with self.assertRaises(ValueError):
                cap(100000,4000,v,'.01','.01')

if __name__=='__main__': unittest.main()
