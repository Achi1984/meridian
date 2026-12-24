import unittest
from types import SimpleNamespace
from run95 import route,size,account,np

def fixture(coin='X'):
    r=SimpleNamespace(coin=coin,day='2023-01-01',age=14,entry=100.,exit=100.)
    return r,np.full((120,4),100.),np.zeros(121)

class TestRisk(unittest.TestCase):
    def test_sizes(self):
        self.assertEqual([size('vol',v) for v in [0,.025,.05,.1,.3]],[500,500,250,125,125])
        self.assertEqual(size('fixed',.3),250)
        with self.assertRaises(ValueError):
            size('vol',float('nan'))

    def test_funding(self):
        r,b,f=fixture()
        f[8:]=-.05
        f[9:]=-.2
        b[8,1]=106
        t,p=route(r,b,f,'net',7,0)
        self.assertEqual(t,8)
        self.assertAlmostEqual(p[-1],-.1)

    def test_gap(self):
        r,b,f=fixture()
        b[1]=115.
        t,p=route(r,b,f,'net',14,50)
        self.assertEqual(t,1)
        self.assertAlmostEqual(p[-1],1-1.15*1.005-.0014*(1+1.15*1.005))

    def test_trailing_lag(self):
        r,b,f=fixture()
        b[0]=[100,101,85,89]
        b[1]=[89,96,88,94]
        t,p=route(r,b,f,'trail',7,0)
        self.assertEqual(t,1)
        self.assertAlmostEqual(p[-1],1-.89*1.05-.0007*(1+.89*1.05))

    def test_positive_credit_cannot_widen(self):
        r,b,f=fixture()
        f[1:]=.04
        b[2,1]=110
        self.assertEqual(route(r,b,f,'net',7,0)[0],2)

    def test_expiry(self):
        r,b,f=fixture()
        f[120]=-.15
        t,p=route(r,b,f,'net',7,0)
        self.assertEqual(t,120)
        self.assertAlmostEqual(p[-1],-.1514)

    def test_same_hour(self):
        rows=[(*fixture(c),.05,24) for c in 'AABCDE']
        z,m=account(rows,'vol',7,0,False)
        self.assertEqual(list(z.coin),list('ABCD'))
        self.assertAlmostEqual(m['net'],-1.4)
