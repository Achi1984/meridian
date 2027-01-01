import unittest

import numpy as np

from study import MINUTES, account, leg, simulate


class TestReplay(unittest.TestCase):
    def setUp(self):
        self.q, self.m = np.ones((2, 2, MINUTES+1))
        self.cum = np.zeros_like(self.q)
        self.legs = self.q, self.m, self.cum
        self.weights = [(.01, -1)]  # short 150 alt, long 150 ETH

    def sim(self, rule, fee=0.):
        return simulate(1000, self.weights, self.legs, rule, fee)

    def test_sale_one_minute_before_hedge_fill(self):
        self.m[1, 1439:1441] = .97
        t = self.sim("hedge_scale")
        self.assertEqual(t["thirds"], 1)
        self.assertEqual(t["hedges"], 4)

    def test_roundtrip(self):
        self.assertAlmostEqual(self.sim(48, .001)['net'], -.6)
        self.assertAlmostEqual(self.sim(96, .002)['net'], -1.2)
        self.assertEqual(self.sim(120)['exit_min'], 7200)

    def test_even_signal_and_fill(self):
        self.m[1, 1] = .96
        self.q[1, 3] = 1.1
        self.m[1, 60] = .96
        self.q[1, 180] = .98
        minute = self.sim('even_min')
        hour = self.sim('even_hour')
        self.assertEqual(minute['exit_min'], 3)
        self.assertEqual(hour['exit_min'], 180)
        self.assertAlmostEqual(minute['net'], -15)
        self.assertAlmostEqual(hour['net'], 3)

    def test_simultaneous_stages(self):
        self.m[1, 1] = .94
        self.q[1, 2] = .97
        # Both stages fill after the first debit. The next debit is on one third.
        self.cum[0, 2:] += .01
        self.cum[0, 3:] += .01
        t = self.sim('scale_min')
        self.assertEqual(t['thirds'], 2)
        self.assertAlmostEqual(t['funding'], 2)
        self.assertAlmostEqual(t['net'], 1)
        self.assertAlmostEqual(self.sim('scale_hour')['net'], -3)

    def test_individual_stages_once(self):
        self.m[1, 1:] = .973
        self.q[1, 2] = .97
        self.m[1, 10:] = .94
        self.q[1, 11] = .94
        t = self.sim('scale_min', .001)
        self.assertEqual(t['thirds'], 2)
        self.assertAlmostEqual(t['gross'], 4.5)
        self.assertAlmostEqual(t['fees'], .5955)

    def test_daily_hedge(self):
        self.m[1, 1440:] = 1.2  # target +180 ETH
        self.m[1, 1441] = 1.5  # unknown at decision time
        self.q[0, 1441] = 1.1  # 30 added at 1.1
        self.cum[0, 1441:] += .01
        self.cum[0, 1442:] += .01
        t = self.sim('hedge', .001)
        self.assertEqual(t['hedges'], 4)
        self.assertAlmostEqual(t['hedge_fill_turnover'], 33)
        self.assertAlmostEqual(t['funding'], 3.3)
        self.assertAlmostEqual(t['gross'], -3)
        self.assertAlmostEqual(t['fees'], .663)

    def test_coincident_hedge_and_scale(self):
        self.m[1, 1440] = .97  # first third sold. Remaining ETH target 97, not 145.5
        self.q[0, 1441] = 1.1
        self.cum[0, 1442:] += .01
        t = self.sim('hedge_scale')
        self.assertAlmostEqual(t['gross'], 5.3)
        self.assertAlmostEqual(t['funding'], .97)

    def test_minute_liquidation_precedes_planned_exit(self):
        self.m[1, 1] = .94
        self.m[1, 3] = 10
        result = self.sim('even_min')
        self.assertEqual(result['reason'], 'liquidation')
        self.assertEqual(result['exit_min'], 3)
        self.assertAlmostEqual(result['fees'], 16.5)

    def test_minute_drawdown_and_replay(self):
        self.m[1, 5] = 1.2
        rows = [(i, 'flat', self.weights, self.legs) for i in range(7)]
        full, log = account(rows, 96, 0, range(5))
        self.assertEqual(full['n'], 2)
        self.assertAlmostEqual(full['dd'], 3)
        self.assertAlmostEqual(log[0]['balance'], 1000)

    def test_funding_interval_and_gap(self):
        events = [[i, 8, .01] for i in range(0, 121, 8)]
        raw = [self.q[0], self.m[0], events]
        payments = leg(*raw)[2]
        self.assertEqual(payments[0], 0.)
        self.assertAlmostEqual(payments[-1], .15)
        events.pop(3)
        with self.assertRaisesRegex(ValueError, 'funding gap'):
            leg(*raw)
        self.q[0, 47] = np.nan
        with self.assertRaisesRegex(ValueError, 'quotes'):
            leg(*raw)
