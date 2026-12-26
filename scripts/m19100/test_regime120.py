import unittest
from history import LOCK
from regime120 import COINS, Q, START, features, loss_rows, select

T = START+97*Q


class RegimeTests(unittest.TestCase):
    def setUp(self):
        self.prices = {coin:[10.]*99 for coin in COINS}

    def test_completed_closes(self):
        self.prices['BTC'][0] = 5.
        self.prices['BTC'][97] = 1.
        self.assertEqual(features(self.prices,T)['btc_pct'],100.)
        self.prices['BTC'][97] = 1000.
        self.assertEqual(features(self.prices,T)['btc_pct'],100.)

    def test_votes(self):
        for coin in ('ETH','XRP','ADA'):
            self.prices[coin][96] = 11.
        view = features(self.prices,T)
        self.assertFalse(view['breadth'])
        self.assertFalse(view['two_of_three'])
        self.prices['SOL'][96] = 11.
        view = features(self.prices,T)
        self.assertTrue(view['breadth'])
        self.assertTrue(view['two_of_three'])

    def test_cutoff_and_gap(self):
        for ts in (T-Q, T+1, LOCK):
            with self.assertRaises(ValueError):
                features(self.prices,ts)
        self.prices['ETH'][96] = float('nan')
        with self.assertRaises(ValueError):
            features(self.prices,T)

    def test_released_slot(self):
        items = [(T,1.,1.,T+8*Q,{}),(T+Q,1.,1.,T+5*Q,{})]
        self.assertEqual(list(select(items)),items[:1])
        self.assertEqual(list(select(items[1:])),items[1:])

    def test_week_before_classification(self):
        profile = {'range5_pct':1}
        ledger = {'OI':[(T,-3.),(T+Q,5.)], 'Adaptive':[(T,-1.)]}
        profiles = {'OI':{(2024,1):[profile,profile]},'Adaptive':{(2024,1):[profile]}}
        rows = list(loss_rows('test',7,ledger,profiles))
        self.assertFalse(any(row['weeks'] for row in rows if row['scope']=='shared'))
        self.assertEqual(sum(r['weeks'] for r in rows),2)
