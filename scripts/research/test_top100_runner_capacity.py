import copy
import unittest

from test_top100_runner_paper import T, feed, signal
from top100_runner_capacity import capacity_class, track
from top100_runner_paper import DAY, advance, observe_exits


def skipped(at):
    return dict(asset='algorand', symbol='ALGO-USDT', status='skipped', reason='portfolio_limit',
                detectedAt=at, checkedAt=at, capacityAtSkip=dict(openPositions=5, slotsFull=True,
                cashBelowBudget=False, cashUSDT='500'))


class CapacityTest(unittest.TestCase):
    def setUp(self):
        self.baseline = dict(decisions={}, feeBpsPerSide='20')
        self.rows = {}
        self.events = []

    def step(self, at, quote=None):
        baseline_before = copy.deepcopy(self.baseline)
        result = track(self.rows, self.baseline, self.events, at, quote or feed(at),
                       lambda:at, advance, observe_exits)
        self.assertEqual(self.baseline, baseline_before)
        return result

    def add(self, at):
        self.events.append(signal(at))
        self.baseline['decisions'][str(at)] = skipped(at)

    def test_strict_attribution_and_historical_ledger(self):
        old = T-1000
        self.add(old)
        d = skipped(T)
        self.assertEqual(capacity_class(d),'fiveSlotsOnly')
        d['capacityAtSkip']['cashBelowBudget']=True
        self.assertEqual(capacity_class(d),'cashAlsoBinding')
        d.pop('capacityAtSkip')
        self.assertEqual(capacity_class(d),'capacityCauseUnverified')
        self.baseline['decisions']['unknown']=d
        r = self.step(T,lambda _: self.fail('queried old signal'))
        self.assertEqual(r['historicalEventIds'],[str(old)])
        self.assertEqual(r['episodes'],{})
        self.assertIsNone(r['closedSummary']['hypotheticalNetUSDT'])

    def test_exact_intent_independent_lots_and_two_sided_net(self):
        self.step(T-1)
        self.add(T)
        self.step(T)
        self.add(T+1000)
        def tighter_book(symbol):
            spec, book = feed(T+1000,'0.950')(symbol)
            book['asks'][0][0] = '0.951'
            return spec, book
        self.step(T+1000, tighter_book)
        self.assertEqual(self.rows['episodes'][str(T)]['trade']['reason'],'stop')
        # The second opportunity overlaps the same asset's incumbent signal stream.
        self.step(T+DAY+1001, feed(T+DAY+1001,'1.200'))
        r = self.step(T+DAY+2000)
        self.assertEqual((r['closedSummary']['wins'],r['closedSummary']['losses']),(1,1))
        self.assertGreater(float(r['closedSummary']['avoidedLossesUSDT']),0)
        self.assertGreater(float(r['closedSummary']['missedGainsUSDT']),0)
        self.assertEqual(len(r['episodes']),2)

    def test_same_symbol_concurrency_quote_gaps_and_no_backfill(self):
        self.step(T-2)
        self.add(T-1); self.add(T)
        r=self.step(T)
        self.assertEqual(r['statuses'],{'open':2})
        self.step(T+500,feed(T+500, size='1'))
        self.assertEqual(r['openWithFailedLatestExit'],2)
        self.assertIsNone(r['closedSummary']['hypotheticalNetUSDT'])
        self.add(T+1000)
        r=self.step(T+1000,feed(T+900))
        row=r['episodes'][str(T+1000)]
        self.assertEqual((row['status'],row['reason']),('missingExecutionEvidence','book_before_capacity_decision'))
        self.step(T+2000)
        self.assertEqual(r['statuses']['missingExecutionEvidence'],1)

    def test_wide_spread_is_cost_rejection(self):
        self.add(T)
        r=self.step(T,feed(T,'0.950'))
        self.assertEqual(r['statuses'],{'costRejected':1})
        self.assertIn('firstExecutableQuote',r['episodes'][str(T)]['entryDecision'])
