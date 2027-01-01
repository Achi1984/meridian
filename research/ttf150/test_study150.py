import unittest
from study150 import *


class Checks(unittest.TestCase):
    def test_loss(self):
        for v in ([],[100],[100,99],[100,99,99],[100,100,98],[100,99,102]):
            self.assertEqual(loss_factor(v),1)
        self.assertEqual(loss_factor([100,99,98]),.5)

    def test_gap(self):
        self.assertEqual(gross(10,4,10,8,11),-8)
        self.assertEqual(gross(10,0,10,8,11),-20)
        self.assertEqual(gross(0,4,10,8,11),12)

    def test_downtrend(self):
        self.assertTrue(downtrend(list(range(228,0,-1))+[100000],228))
        self.assertFalse(downtrend([10]*228,228))
        with self.assertRaises(ValueError):
            downtrend([],50)

    def case(self,mode,lag=0,prices=None):
        d = {k:[(10,10,1)]*len(DAYS) for k in COINS}
        m = MON[0]
        d['BTC'][m] = (10,12,1)
        d['BTC'][m+1] = (12,11,1)
        d['BTC'][m+2] = (11,10,1)
        w = {t:{} for t in MON}
        w[m] = {'BTC':.5,'ETH':.5}
        alarm = {t:t==m for t in MON}
        div = {j:j==m+1 for j in range(START,len(DAYS))}
        inputs = w,alarm,dict.fromkeys(MON,'bull'),alarm,div
        return replay(d,inputs,mode,0,lag,prices)

    def test_bear(self):
        r,_,_ = self.case('bear')
        self.assertEqual(r['end'],1000)
        self.assertEqual(r['events'],{'bear':1})

    def test_relative(self):
        r,_,_ = self.case('relative')
        self.assertEqual(r['events']['exit_ETH'],1)
        self.assertEqual(r['events']['cut'],1)

    def test_restore(self):
        r,rows,_ = self.case('restore')
        self.assertEqual(r['events'],{'cut':1,'back':1})
        self.assertAlmostEqual(rows[MON[0]+2-START]['equity'],500+125+1500/11+250)

    def test_delay(self):
        r,_,legs = self.case('ttf95',1)
        self.assertEqual(legs[0][0],str(DAYS[MON[0]+1]))
        self.assertLess(r['end'],1000)

    def test_missing_hour(self):
        with self.assertRaises(KeyError):
            self.case('ttf95',prices={})

    def test_mismatch(self):
        with self.assertRaises(ValueError):
            self.case('ttf95',prices={('BTC',DAYS[MON[0]],0):11})

    def test_drawdown(self):
        _,rows,_ = self.case('ttf95')
        out = attribution(rows)
        self.assertAlmostEqual(sum(out['gross'].values())-out['cost'],out['low']-out['high'])
