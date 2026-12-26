"""Independent synthetic checks for M19.119/120. No archive or market access."""
import unittest
from datetime import datetime
from zoneinfo import ZoneInfo

from portfolio120 import simulate

START = int(datetime(2025, 1, 6, tzinfo=ZoneInfo('UTC')).timestamp()) * 1000
LOCK = int(datetime(2027, 1, 1, tzinfo=ZoneInfo('Europe/Vienna')).timestamp()) * 1000
MIN = 60000
WEEK = 7 * 24 * 60 * MIN


def trade(start, ret, length=60*MIN):
    return start, start + length, ret, ret


def history(count):
    # Equal, variable gains make both sources perfectly positively correlated.
    return {name: [trade(START + i*WEEK + MIN, .01 * (1 + i % 2))
                   for i in range(count)] for name in ('ALGO', 'B')}


class PortfolioTiming(unittest.TestCase):
    def assert_budget(self, audit, bp):
        for ts in sorted({row['entry'] for row in audit}):
            active = [r for r in audit if r['entry'] <= ts < r['exit']]
            equity = next(r['equity'] for r in active if r['entry'] == ts)
            self.assertEqual(len(active), len({r['name'] for r in active}))
            self.assertTrue(all(r['notional'] >= 0 for r in active))
            self.assertLessEqual(sum(r['notional'] for r in active)*(1+bp/10000),
                                 min(1000.,equity)+1e-8)

    def test_equal_split_and_full_cost(self):
        for bp in (7,14):
            ledger = {k:[trade(START,.015)] for k in ('ALGO','B','C')}
            trades,audit = simulate(ledger,bp,START)
            self.assertEqual(len(audit),3)
            sizes = {r['name']:r['notional'] for r in audit}
            self.assertAlmostEqual(sizes['B'],sizes['C'])
            self.assertAlmostEqual(sizes['ALGO'],2*sizes['B'])
            self.assertAlmostEqual(sum(v for _,v in trades),sum(sizes.values())*.015)
            self.assert_budget(audit,bp)

    def test_exit_releases_cash_before_next_entry(self):
        ts = START + 60*MIN
        ledger = {k:[trade(START,-.10),trade(ts,.01)] for k in ('ALGO','B')}
        _, audit = simulate(ledger,14,START)
        old = [r for r in audit if r['entry']==START]
        new = [r for r in audit if r['entry']==ts]
        self.assertEqual((len(old),len(new)),(2,2))
        equity = 1000 - .10*sum(r['notional'] for r in old)
        for row in new:
            self.assertAlmostEqual(row['equity'],equity)
        self.assert_budget(audit,14)

    def test_no_same_sleeve_overlap(self):
        streams = {'ALGO':[trade(START,.05),trade(START+10*MIN,.01)],
                   'B':[trade(START+MIN,.02)]}
        try:
            _,audit = simulate(streams,7,START)
        except ValueError:
            return  # Rejecting invalid source streams also prevents a double fill.
        self.assertEqual(sum(r['name']=='ALGO' for r in audit),1)
        self.assert_budget(audit,7)

    def test_thirteen_completed_weeks_and_reset(self):
        streams = history(14)
        _,audit = simulate(streams,7,START,dynamic=True)
        self.assertEqual(len(audit),28)
        for row in audit:
            target = .25 if row['entry'] >= START+13*WEEK else .50
            self.assertAlmostEqual(row['wa'],target)
            self.assertAlmostEqual(row['wb'],target)
        self.assert_budget(audit,7)
        _,reset = simulate(streams,7,START+WEEK,dynamic=True)
        self.assertEqual(len(reset),26)
        for row in reset:
            self.assertEqual((row['wa'],row['wb']),(.5,.5))

    def test_current_week_outcomes_cannot_change_targets(self):
        ts = START + 13*WEEK
        def targets(change):
            streams = history(13)
            for k,ret in [('ALGO',change),('B',-change)]:
                streams[k] += [trade(ts+MIN,ret),trade(ts+120*MIN,.01)]
            _,audit = simulate(streams,14,START,dynamic=True)
            return [(r['wa'],r['wb']) for r in audit if r['entry']==ts+120*MIN]
        self.assertEqual(targets(.35),targets(-.35))
        self.assertEqual(len(targets(.35)),2)

    def test_vienna_cutoff(self):
        for ts in (LOCK-60*MIN,LOCK):
            with self.assertRaises(ValueError):
                simulate({'ALGO':[trade(ts,.01)],'B':[trade(START,.01)]},7,START)

    def test_expired_outlier_not_in_window(self):
        streams = history(15)
        streams['B'][0] = trade(START+MIN,1.0)
        _,audit = simulate(streams,7,START,dynamic=True)
        last = [r for r in audit if r['entry'] >= START + 14*WEEK]
        self.assertEqual(len(last),2)
        for row in last:
            self.assertAlmostEqual(row['wa'],.25)
            self.assertAlmostEqual(row['wb'],.25)
