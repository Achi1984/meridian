from unittest import TestCase
from replay60 import D,size,execute,midpoint,funding,FEE

class Tests(TestCase):
    def test_exact_fee(self):
        self.assertEqual(size({D('1'):11},D('100.07')),(10,D('100.07')))
    def test_fee_reserved(self):
        self.assertEqual(size({D('1'):11},100)[0],9)
    def test_no_lot(self):
        with self.assertRaises(ValueError):size({D('1'):10},9)
    def test_depth(self):
        with self.assertRaises(ValueError):size({D('1'):1},100)
    def test_partial(self):
        with self.assertRaises(ValueError):execute({D(1):2},3,True)
    def test_side(self):
        b={D('1'):1,D('2'):2}
        self.assertEqual(execute(b,2,True)[0],30)
        self.assertEqual(execute(b,2,False)[0],40)
    def test_locked(self):
        with self.assertRaises(ValueError):midpoint({'bids':{2:1},'asks':{2:1}})
    def test_clock(self):
        self.assertEqual(funding(10,20,1,{10:D('.1'),20:D('-.01')},{20:D('1')}),
                         (D('-.1'),[20]))
    def test_budget_drift(self):
        n,_=size({D('1'):11},D('100.07'))
        cost,_=execute({D('1.001'):11},n,True)
        self.assertGreater(cost*(1+FEE),D('100.07'))
        self.assertEqual(n,10)
