import unittest
from unittest.mock import patch
from history import LOCK, M
from features135 import START, END, Q
from signals140 import confirmed, confirmations, DELAYS


class Confirmation(unittest.TestCase):
    def setUp(self):
        self.t=START+9*Q
        self.closes={s:[1.]*17 for s in ('BTC','ETH')}

    def test_exact_delay_and_strict(self):
        for s in self.closes.values():
            for i in (9,10,12,16):
                s[i]=2.
        self.closes['BTC'][10]=1.
        self.closes['ETH'][12]=.9
        self.assertEqual([confirmed(self.t,k,self.closes) for k in DELAYS],[True,False,False,True])

    def test_no_future_bar(self):
        series={s:{8:1.,9:2.} for s in self.closes}
        self.assertTrue(confirmed(self.t,15,series))

    def test_entry_offset(self):
        with patch('signals140._bars',side_effect=lambda root,s:dict(close=self.closes[s])):
            row=(self.t+5*M,)
            self.assertEqual(confirmations(None,[row]),{(self.t,k):False for k in DELAYS})
            with self.assertRaises(ValueError):
                confirmations(None,[row,row])

    def test_invalid(self):
        for t,k in [(LOCK,15),(END-Q,30),(self.t,45),(self.t+M,15)]:
            with self.assertRaises(ValueError):
                confirmed(t,k,self.closes)
        self.closes['ETH'][9]=float('nan')
        with self.assertRaises(ValueError):
            confirmed(self.t,15,self.closes)
