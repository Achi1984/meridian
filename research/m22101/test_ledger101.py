import unittest
from ledger101 import LOCK, account, trade


class LedgerTest(unittest.TestCase):
    def setUp(self):
        self.x=dict(action='exit',at=900000,exit_time=4500000,price=11.,entry=10.,
                    qty=10.,entry_fee=.07,exit_fee=.077,funding=.1,net=9.753)

    def test_long(self):
        r=trade('v12-algo-paper',self.x)
        self.assertEqual((r['symbol'],r['side'],r['size'],r['gross']),('ALGO',1,100.,10.))
        self.assertAlmostEqual(r['fee'],.147)
        self.assertAlmostEqual(r['credit'],-.1)

    def test_maker_signal(self):
        e=dict(action='exit',coin='OKB',at=900000+28800000,cost=.09,net=-.08,
               position=dict(at=903000,signal=900000,qty=10.,entry=10.,mark=10.,funding=-.01))
        r=trade('v12-maker108',e)
        self.assertEqual((r['at'],r['exit'],r['credit']),(900000,e['at'],.01))

    def test_basket(self):
        row=trade('v12-corr-5000',dict(self.x,coin='LTC',cost=.147))
        self.assertEqual((row['symbol'],row['exit']),('LTC',4500000))

    def test_mismatch_and_cutoff(self):
        for k,v in [('qty',0),('net',9.),('exit_time',LOCK),('funding',float('nan'))]:
            with self.subTest(k=k),self.assertRaises(ValueError):
                trade('v12-algo-paper',dict(self.x,**{k:v}))

    def test_incomplete_pairs(self):
        state=dict(market='ALGO-USDT-SWAP',mode='paper',live=False,position=None,
                   initial=1000,start=900000,observed_until=5400000,next=5400000,closed=1)
        with self.assertRaises(ValueError):
            account('v12-algo-paper',state,[self.x])
