import unittest
from experiment import *


class Checks(unittest.TestCase):
    def test_strict(self):
        self.assertTrue(warning(1,49,50))
        self.assertFalse(warning(0,49,50))
        self.assertFalse(warning(1,49,49))
        with self.assertRaises(ValueError):
            warning(1,100,99)

    def test_vol(self):
        self.assertEqual(scale([0]*28),1)
        self.assertAlmostEqual(scale([.1,-.1]*14),.2/(.1*math.sqrt(365*28/27)))
        for bad in ([0]*27,[float('nan')]*28):
            with self.assertRaises(ValueError):
                scale(bad)

    def test_point_in_time(self):
        d = {'BTC':[(1,1,1)]*29+[(1,2,1)]}
        self.assertEqual(returns(d,29,{'BTC':1}),[0]*28)
        self.assertEqual(returns(d,30,{'BTC':.5})[-1],.5)

    def test_cash(self):
        r = {'w':{},'breadth':True,'vol':1,'funding':True}
        for m in MODES:
            self.assertEqual(weights(r,m,.7),{})

    def test_allocation(self):
        r = {'w':{'BTC':.5,'ETH':.5},'breadth':True,'vol':.6,'funding':False}
        self.assertEqual(weights(r,'joint',1),{'BTC':.15,'ETH':.15})
        self.assertEqual(weights(r,'rotate',1),{'BTC':1})
        self.assertEqual(weights(r,'funding',1),r['w'])
        self.assertEqual(weights(r,'breadth',1),{'BTC':.25,'ETH':.25})

    def test_delay(self):
        d = {k:[(1,1,1)]*len(DAYS) for k in COINS}
        d['BTC'][MON[0]] = (.5,1,1)
        plan = {MON[0]:{'BTC':1}}
        self.assertEqual(simulate(d,plan,0,0)[0]['end'],2000)
        self.assertEqual(simulate(d,plan,0,1)[0]['end'],1000)

    def test_turnover(self):
        d = {k:[(1,1,1)]*len(DAYS) for k in COINS}
        plan = {i:{'BTC':1} for i in MON}
        self.assertAlmostEqual(simulate(d,plan,21,0)[0]['end'],1000*.9979/1.0021,2)

    def test_calendar(self):
        self.assertEqual(len(MON),261)
        self.assertEqual(str(DAYS[MON[0]-8]),'2021-12-26')
        self.assertEqual(str(DAYS[MON[-1]-2]),'2026-12-26')
