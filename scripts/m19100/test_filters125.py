import unittest
from filters125 import flags, inputs, passed, COINS, Q, START
from history import LOCK


class Filters(unittest.TestCase):
    def test_strict_breadth(self):
        for other,allow in (([1,1,0,0],True),([1,1,1,0],False)):
            self.assertEqual(flags(.2,0,other,.3,0,0,.1,.1),(allow,allow,False))

    def test_strict_relative(self):
        self.assertEqual(flags(-.2,-.1,[0]*4,-.1,-.1,.1,.1,.1),(True,False,False))
        self.assertEqual(flags(-.2,-.1,[0]*4,-.09,-.2,.1,.1,0),(True,True,False))

    def test_independent_reversal(self):
        self.assertEqual(flags(.2,.2,[1]*4,.3,-.2,.1,.1,.1),(False,False,True))

    def test_invalid(self):
        for group in ([1,1,1],[1,1,1,True],[1,1,1,float('nan')]):
            with self.assertRaises(ValueError):
                flags(1,1,group,1,1,1,1,1)

    def test_exact_lags_no_future(self):
        tables = {s:[1.]*103 for s in (*COINS,'ALGO')}
        b = tables['BTC']
        b[0],b[4],b[96],b[100],b[101] = 4.,2.,3.,6.,999.
        t = START+101*Q
        v = inputs(tables,t)
        self.assertEqual((v[0],v[4],v[6]),(2.,-.25,1.))
        b[101] = 0.
        self.assertEqual(inputs(tables,t),v)
        for ts in (t-Q,t+1,LOCK):
            with self.assertRaises(ValueError):
                inputs(tables,ts)

    def test_missing_own_is_inconclusive(self):
        ref = dict(own=-1,dd_pct=4,total=10)
        self.assertFalse(passed(dict(own=None,common=1,total=10,dd_pct=2),ref))
        self.assertTrue(passed(dict(own=1,common=1,total=9,dd_pct=4),ref))
