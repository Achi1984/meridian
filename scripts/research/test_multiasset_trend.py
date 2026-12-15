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


    def test_partial_entry_keeps_idle_cash_and_closed_costs(self):
        self.market['GLD'][self.days[20]] = (100, 120)
        self.market['GLD'][self.days[21]] = (130, 95)
        full = self.run_policy('trend')
        half = replay(self.market, self.days, self.days[20], self.days[-1], 'trend',
                      entry_fraction=.5)
        self.assertAlmostEqual(full['netPnlUsd']/2, half['netPnlUsd'], places=3)
        loss, = half['largestClosedLossesByEntry']
        self.assertEqual((loss['entrySession'], loss['exitSession']),
                         (str(self.days[21]), str(self.days[22])))
        self.assertAlmostEqual(loss['netPnlUsd'], half['netPnlUsd'], places=4)

    def test_peak_to_trough_contributions_include_offsets(self):
        self.market['GLD'][self.days[20]] = (100, 160)
        self.market['GLD'][self.days[21]] = (100, 90)
        self.market['SPY'][self.days[21]] = (100, 120)
        interval = self.run_policy('hold')['worstDrawdownInterval']
        self.assertEqual(interval['peakSession'], str(self.days[20]))
        contributions = interval['changeUsdBySymbol']
        self.assertLess(contributions['GLD'], 0)
        self.assertAlmostEqual(sum(contributions.values()), interval['troughUsd']-interval['peakUsd'])

    def test_volatility_cap_uses_only_previous_returns(self):
        for i in range(21):
            self.market['SLV'][self.days[i]] = (100, 120 if i % 2 else 90)
        r = replay(self.market, self.days, self.days[21], self.days[23], 'hold', vol_cap=.15)
        purchases = {t['symbol']: t['notionalUsd'] for t in r['fills']}
        self.assertLess(purchases['SLV'], 30)
        self.assertGreater(purchases['GLD'], 330)
        self.assertLess(r['peakCloseExposurePct'], 75)
        self.market['SLV'][self.days[21]] = (100, 500)
        updated = replay(self.market, self.days, self.days[21], self.days[23], 'hold', vol_cap=.15)
        self.assertEqual(updated['fills'], r['fills'])


    def test_paired_scorecard_pending_tie_and_leader(self):
        from datetime import datetime, timezone
        from multiasset_trend import scorecard, FORWARD
        from multiasset_scorecard import render
        now = datetime.now(timezone.utc)
        acct = dict(sessions=0, netLiquidationUsd=1000, netPnlUsd=0, maxCloseDrawdownPct=0)
        data = {k: acct.copy() for k in ('trendVolCapped', 'holdVolCapped')}
        pending = scorecard(data, [FORWARD-timedelta(days=3)], now)
        self.assertEqual(pending['status'], 'pending')
        self.assertIsNone(pending['leader'])
        self.assertIsNone(pending['trendMinusHoldUsd'])
        self.assertIn('Ausstehend', render(pending))
        with self.assertRaises(ValueError):
            scorecard(data, [FORWARD], now)
        for ledger in data.values():
            ledger['sessions'] = 1
        self.assertEqual(scorecard(data, [FORWARD], now)['leader'], 'tie')
        data['holdVolCapped']['netPnlUsd'] = .25
        card = scorecard(data, [FORWARD], now)
        self.assertEqual((card['leader'], card['trendMinusHoldUsd']), ('holdVolCapped', -.25))
