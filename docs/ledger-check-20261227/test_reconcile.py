import unittest
from reconcile import ledger, young, funding, H


class Audit(unittest.TestCase):
    def setUp(self):
        self.row = dict(open=0, closed=1, start_ms=0, observed_ms=1800000,
                        total_net_usdt=.86, blocked=0, missed=1)
        self.a = dict(action='entry',at=1,qty=1,entry=100,entry_fee=.07)
        self.b = self.a | dict(action='exit',exit_time=2,price=100,exit_fee=.07,
                               funding=-1,gross=0,net=.86)
        self.trade = dict(entryBar=0,exitBar=H,unverifiedFundingHours=[H],
                          entry=100,exit=100,fees={'m':.1},funding={'m':0},net={'m':-.1})
        self.ev = dict(instrument='BTC-USDT-SWAP',observed=10*H,
                       rates=[[0,.001],[8*H,.001]],opens=[[0,100],[H,100]])

    def test_credit(self):
        fee, flow = ledger(self.row,[self.b,self.a,dict(action='comparison')])
        self.assertAlmostEqual(fee,.14)
        self.assertEqual(flow,1)

    def test_corruption(self):
        for change in (dict(funding=1),dict(entry_fee=.08),dict(exit_fee=0),
                       dict(gross=1),dict(net=float('nan')),dict(exit_time=0)):
            with self.assertRaises(ValueError):
                ledger(self.row,[self.a,self.b|change])

    def test_duplicate(self):
        with self.assertRaises(ValueError):
            ledger(self.row,[self.a,self.b,self.b])

    def test_intervals(self):
        e = dict(action='missed',windows=1,until=1800000)
        self.assertEqual(young(self.row,[e]),({900000},{}))
        with self.assertRaises(ValueError):
            young(self.row,[e,e])

    def test_no_payment(self):
        self.assertEqual(funding(self.trade,self.ev,1,'m',10*H),1)

    def test_gap(self):
        for rates in ([[0,.001]],[[0,.001],[H,.02],[8*H,.001]]):
            with self.assertRaises(ValueError):
                funding(self.trade,self.ev|dict(rates=rates),1,'m',10*H)
