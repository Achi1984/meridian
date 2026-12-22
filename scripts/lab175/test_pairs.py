import unittest
from pairs import BAR,leg,margin,claude,evaluate


class PairTests(unittest.TestCase):
    def setUp(self):
        self.b=[dict(time=i*BAR,open=100.,close=100.,volume=1.) for i in range(120)]
        self.a=[r.copy() for r in self.b]

    def test_equal_legs_and_exit_funding(self):
        self.a[16]['open']=102
        x,_=leg(self.a,{0:.1,16*BAR:.001},0,1,125)
        y,_=leg(self.b,{16*BAR:.001},0,-1,125)
        self.assertAlmostEqual(x['net']+y['net'],2.5-.0008*502.5-.0025)

    def test_ex_ante(self):
        self.a[95]['close']=102
        t=96*BAR
        self.assertGreater(margin(self.a[:96],self.b[:96],{t:.1},{},t,1),0)
        self.assertLess(margin(self.a[:96],self.b[:96],{t-BAR:.003},{},t,1),0)

    def test_turn_and_missing(self):
        self.assertEqual(claude(self.a[:96],self.b[:96]),0)
        for i in range(80,96):
            self.a[i]['close']=100+(i-79)*.1
        self.a[95]['close']=101.4
        self.assertEqual(claude(self.a[:96],self.b[:96]),-1)
        p={'ETH':(self.a,{}),'SOL':(self.a,{}),'BTC':(self.b,{})}
        r,rows=evaluate(p,96*BAR,120*BAR,'claude')
        self.assertEqual(len(rows),2)
        self.assertAlmostEqual(r['net'],-.8)
        self.b.pop(97)
        self.assertRaises(ValueError,evaluate,p,96*BAR,120*BAR,'claude')
