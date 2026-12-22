import unittest
from hunter import BAR, DAY, signals, COINS

T = 8*DAY


def market():
    rows = [dict(time=t,open=100.,high=100.1,low=99.9,close=100.,volume=100.)
            for t in range(0,T+2*BAR,BAR)]
    return rows, {t:.00002 for t in range(0,T+BAR,32*BAR)}


class TestHunter(unittest.TestCase):
    def setUp(self):
        self.p = {k:market() for k in ('BTC','ETH','SOL','BINANCE')}

    def hit(self,key,coin='BTC'):
        return signals(key,coin,self.p,T,T+2*BAR)

    def test_settlement_waits(self):
        r=self.p['BTC'][1]
        r[T]=.0002
        self.assertEqual(self.hit('funding'),{T+BAR:-1})
        r[T]=-.0002
        self.assertEqual(self.hit('funding'),{T+BAR:1})
        r[T-DAY]=r[T-2*DAY]=r[T-3*DAY]=.0003
        self.assertEqual(self.hit('funding'),{})

    def test_flush_breakout(self):
        a=self.p['BTC'][0]
        a[-4].update(low=97,close=97,volume=200)
        a[-3].update(open=97,low=97,close=98)
        self.assertEqual(self.hit('flush'),{T:1})
        a[-3].update(high=102,close=102,volume=200)
        self.assertEqual(self.hit('volume'),{T:1})
        a[-3]['volume']=199
        self.assertEqual(self.hit('volume'),{})

    def test_pair_crossing(self):
        for i in (-3,-2):
            self.p['ETH'][0][i].update(high=102,close=102)
            self.p['BINANCE'][0][i].update(low=99,close=99)
        self.assertEqual(self.hit('relative','ETH'),{T:1})
        self.assertEqual(self.hit('spread'),{T:-1})
        self.p['BINANCE'][0].pop(-3)
        self.assertRaises(ValueError,self.hit,'spread')

    def test_no_future_entry(self):
        for key,coins in COINS.items():
            coin=coins[0]
            self.p[coin][0][-2].update(high=105,close=105,volume=800)
            self.assertNotIn(T,self.hit(key,coin))
