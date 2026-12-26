"""Timing and PnL checks for delayed cross-market exits."""
import unittest
from history import LOCK, M
from transfer155 import trigger, net, BEGIN


class Transfer155(unittest.TestCase):
    def setUp(self):
        self.b = [dict(time=BEGIN+15*i*M,volume=10 if i<2 else 4,close=105.,open=100.)
                  for i in range(34)]
        self.oi = {BEGIN+25*M:'12', BEGIN+55*M:'10'}

    def test_strict_and_completed(self):
        self.b[4].update(volume=999,close=50)
        self.assertTrue(trigger(self.b[:4],0,100,self.oi,60))
        self.assertFalse(trigger(self.b,0,105,self.oi,60))
        self.b[3]['volume'] = 16
        self.assertFalse(trigger(self.b,0,100,self.oi,60))

    def test_oi_tie_and_gap(self):
        self.oi[BEGIN+55*M] = '12'
        self.assertFalse(trigger(self.b,0,100,self.oi,60))
        del self.oi[BEGIN+55*M]
        self.oi[BEGIN+60*M] = '1'
        self.assertIsNone(trigger(self.b,0,100,self.oi,60))

    def test_later_signals(self):
        for k in (120,180):
            i = k//15
            self.b[i-2]['volume'] = 1
            oi = {ts+(k-60)*M:x for ts,x in self.oi.items()}
            self.assertTrue(trigger(self.b[:i],0,100,oi,k))

    def test_delay_and_funding(self):
        self.b[5]['open'] = 110
        rates = {BEGIN:.25, BEGIN+60*M:.01,BEGIN+75*M:-.01,BEGIN+90*M:.5}
        r = net(self.b,0,100,rates,60)
        for bp in (7,14):
            self.assertAlmostEqual(r[bp],(10 - 1 + 1.1 - 210*bp/10000)/100)

    def test_last_window_and_lock(self):
        self.b[33]['open'] = 90.
        self.assertAlmostEqual(net(self.b,0,100,{},480)[7],-.1-1.9*.0007)
        self.b[0]['time'] = LOCK-75*M
        with self.assertRaises(ValueError):
            net(self.b,0,100,{},60)
