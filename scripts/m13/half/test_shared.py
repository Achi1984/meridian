import unittest
from types import SimpleNamespace
from datetime import date
import numpy as np
from shared import simulate
from replay import verify


def toy(name='A',part=1):
    return SimpleNamespace(coin=name,day=date(2025,1,1),age=7,side=-1,alarm=None,part=part,
        price=np.array([1.,1.05,.95]),funding=np.array([0.,.01,.03]),vol=.1,stop=(2,.95,'time'))


class Half(unittest.TestCase):
    def test_half(self):
        a=toy()
        stats,ledger=simulate([a],{},10)
        verify([a],ledger,10)
        r=ledger[0]
        self.assertAlmostEqual(r['funding']/r['amount'],.02)
        self.assertAlmostEqual(r['net']/r['amount'],.018)
        self.assertAlmostEqual(r['planned'],5)

    def test_no_partial_at_exit(self):
        a=toy(part=2)
        stats,ledger=simulate([a],{},10)
        self.assertIsNone(ledger[0]['partial'])
        verify([a],ledger,10)

    def test_shared_daily_limit(self):
        b=toy('B')
        b.age=60
        stats,ledger=simulate([b,toy()],{},10)
        self.assertEqual(stats['same_day'],1)
        self.assertEqual(ledger[0]['coin'],'A')

    def test_corruption(self):
        a=toy()
        _,ledger=simulate([a],{},10)
        ledger[0]['net']+=.01
        with self.assertRaises(AssertionError):
            verify([a],ledger,10)
