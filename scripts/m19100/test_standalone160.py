"""Synthetic timing, boundary and funding checks for standalone profiles."""
from unittest import TestCase
from history import LOCK
from standalone160 import directions, events, unit, account, BEGIN, Q


class Standalone(TestCase):
    def setUp(self):
        self.bars = [dict(time=BEGIN+(i-20)*Q,high=110.,low=90.,
                          open=100.,close=100.,volume=100.) for i in range(38)]

    def test_exact_breakout(self):
        prior = self.bars[:16]
        prior[7]['high'] = 999
        def trade(p,close):
            return directions(prior,dict(high=120.,low=80.,close=close),p)
        self.assertEqual(trade('P',110)['base'],0)
        self.assertEqual(trade('P',111)['Pb'],1)
        self.assertEqual(trade('b',89)['Pb'],-1)
        self.assertEqual(trade('b',111)['Pb'],0)
        self.assertEqual(trade('D',111)['base'],1)

    def test_single_sweep(self):
        def signal(low,high,close):
            return directions(self.bars[:16],dict(low=low,high=high,close=close),'D')['D']
        self.assertEqual(signal(89,110,100),1)
        self.assertEqual(signal(90,111,100),-1)
        self.assertEqual(signal(89,111,100),0)
        self.assertEqual(signal(89,110,90),0)
        self.assertEqual(signal(90,111,110),0)
        self.assertEqual(signal(90,110,100),0)

    def test_signal_candle_excluded(self):
        def shape(bars):
            self.assertEqual([r['time'] for r in bars],list(range(BEGIN-17*Q,BEGIN-Q,Q)))
            return 'P'
        self.bars[19].update(close=112.,high=115.)
        series = events(self.bars,{},shape)
        self.assertEqual(series['Pb'],series['base'])
        self.assertEqual(series['Pb'][0][:3],(BEGIN+Q,BEGIN+17*Q,1))

    def test_funding_sign_and_boundary(self):
        self.bars[37]['open'] = 105.
        rates = {BEGIN+Q:.5, BEGIN+17*Q:.01}
        for sign in (-1,1):
            values = unit(self.bars,rates,21,sign)
            for bp in (7,14):
                self.assertAlmostEqual(values[bp],(sign*3.95-205*bp/10000)/100)

    def test_sell_before_reentry(self):
        rows = [(BEGIN+i*Q,BEGIN+(i+16)*Q,1,{7:.01}) for i in (1,5,17)]
        result = account(rows,BEGIN,BEGIN+34*Q,7)
        self.assertEqual(result['n'],2)
        self.assertAlmostEqual(result['net'],20/1.0007)
        with self.assertRaises(ValueError):
            account(rows,BEGIN,LOCK,7)
