import unittest
from run import *


class Checks(unittest.TestCase):
    def test_gap(self):
        rows = [(10,10,1)]*15
        self.assertAlmostEqual(atr(rows,[(11,9)]*14+[(20,18)],14),36/14)
        with self.assertRaises(ValueError):
            atr(rows,[],13)

    def test_impact(self):
        a = impact([-.2,.1,.3],[.2,-.1,.4])
        self.assertEqual((a['avoided_loss_pp'],a['foregone_gain_pp']),(20,10))

    def test_drawdown(self):
        r = summary([900,1200]+[840]*(END-START-2),0)
        self.assertEqual(r['dd'],-30)
        with self.assertRaises(ValueError):
            summary([0],0)

    def replay(self,mode,lag=0):
        d = {k:[(10,10,1)]*END for k in COINS}
        m = MON[0]+lag
        d['BTC'][m] = (10,15,1)
        d['BTC'][m+1] = (15,11,1)
        d['BTC'][m+2] = (12,12,1)
        sig = {i:('cash',0,None,None) for i in MON}
        sig[MON[0]] = ('weak',0,None,None)
        ranges = {k:[1]*END for k in COINS}
        flags = {i:(True,True) for i in range(START,END)}
        return long_run(d,(ranges,sig,flags),mode,0,lag)

    def test_stop_at_open(self):
        r,w,_ = self.replay('atr')
        self.assertEqual(r['sales'],{'atr':1})
        self.assertAlmostEqual(w[0],.1)

    def test_cross_precedence(self):
        r,w,_ = self.replay('joint')
        self.assertEqual(r['sales'],{'cross':1})
        self.assertAlmostEqual(w[0],.25)

    def test_once(self):
        r,w,_ = self.replay('div')
        self.assertEqual(r['sales'],{'div':1})
        self.assertAlmostEqual(w[0],.125)

    def test_delay(self):
        r,w,_ = self.replay('atr',1)
        self.assertEqual(r['sales'],{'atr':1})
        self.assertAlmostEqual(w[0],0)

    def test_funding_boundary(self):
        d = {'BTC':[(1,END-i,1) for i in range(END)]}
        sig = {i:('weak',0,None,None) for i in MON}
        sig[MON[0]] = ('cash',0,None,None)
        n = END-START
        payments = [1.]*(3*n)
        payments[3*(MON[0]-START)] = 100
        payments[3*(MON[1]-START)] = 2
        r = short_run(d,sig,([(0,100,100)]*n,payments),0,0)
        self.assertEqual(r['funding'],110)
        self.assertEqual(r['trades'],1)
