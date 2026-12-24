import unittest
from decimal import Decimal

from trend85 import build, proxy, summary


class TrendTest(unittest.TestCase):
    def test_strictly_prior(self):
        p = {str(i): 10 for i in range(10,52)}
        p['50'] = 1
        self.assertEqual(build(p), {'50': (0, 0), '51': (-1, -1)})

    def test_exact_windows(self):
        p = {str(i): 10 for i in range(10,51)}
        p['29'] = 11
        p['40'] = 15
        self.assertEqual(build(p)['50'], (1, -1))

    def test_flat_and_forced_liquidation(self):
        dates = ['2026-11-27', '2026-11-28', '2026-11-29', '2026-11-30']
        p = dict(zip(dates, map(Decimal, [5, 6, 6, 3])))
        s = dict(zip(dates, [(1,), (0,), (1,), (1,)]))
        trades = proxy(p, s, 0, 10)
        self.assertEqual(trades, [(dates[0], dates[1], Decimal('9.89')),
                                  (dates[2], dates[3], Decimal('-25.075'))])
        self.assertEqual(summary(trades)['ex5'], Decimal('-25.075'))
        self.assertIsNone(summary(trades[1:])['share5'])
