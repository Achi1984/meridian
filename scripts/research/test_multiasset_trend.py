from datetime import date, timedelta
import unittest

from multiasset_trend import COST, SYMBOLS, prices, replay


class MultiassetTest(unittest.TestCase):
    def setUp(self):
        self.days = [date(2026, 1, 1)+timedelta(days=i) for i in range(24)]
        self.market = {s: {d: (100, 100) for d in self.days} for s in SYMBOLS}

    def run_policy(self, policy):
        return replay(self.market, self.days, self.days[20], self.days[-1], policy)

    def test_equal_benchmark_single_budget_and_two_sided_cost(self):
        r = self.run_policy('hold')
        self.assertAlmostEqual(r['netLiquidationUsd'], 1000*(1-COST)/(1+COST), places=4)
        self.assertEqual(len(r['fills']), 3)
        self.assertEqual(self.run_policy('cash')['netPnlUsd'], 0)

    def test_decision_cannot_see_own_close(self):
        self.market['GLD'][self.days[20]] = (100, 120)
        self.market['GLD'][self.days[21]] = (130, 95)
        r = self.run_policy('trend')
        self.assertEqual([(t['side'], t['modeledOpenSession']) for t in r['fills']],
                         [('buy', str(self.days[21])), ('sell', str(self.days[22]))])
        self.assertLess(r['netPnlUsd'], 0)

    def test_missing_data_and_factor_adjustment(self):
        chart = dict(meta=dict(symbol='SPY', currency='USD', exchangeTimezoneName='America/New_York'),
                     timestamp=[1767290400], indicators=dict(quote=[dict(open=[40], close=[50])],
                     adjclose=[dict(adjclose=[25])]))
        d = self.days[0]
        self.assertEqual(prices(chart, 'SPY', [d])[d], (20, 25))
        with self.assertRaises(ValueError):
            prices(chart, 'SPY', self.days)
