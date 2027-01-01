import copy
import unittest
from datetime import datetime, timezone

from test_top100_runner_paper import T, feed, signal
from top100_runner_breadth import ARMS, FLOATING, gate, snapshot, update
from top100_runner_coverage import STEP
from top100_runner_paper import advance


def iso(t):
    return datetime.fromtimestamp(t/1000, timezone.utc).isoformat()


class ComparisonTest(unittest.TestCase):
    def test_exact_hour_same_market_and_fresh_rank(self):
        market = dict(exchange='okx', symbol='BTC-USDT', base='BTC', quote='USDT')
        row = dict(id='bitcoin', rank=1, fresh=True, rankObservedAt=iso(T), intervals=dict(market=market))
        discovery = dict(observedAt=iso(T), assets=[row])
        series = dict(bitcoin=dict(**market, bars=[[T-13*STEP, 1, 1], [T-STEP, 2, 2]]))
        snap = snapshot(discovery, series, 'a', T)
        self.assertEqual(snap['votes'], {'bitcoin':True})
        series['bitcoin']['symbol'] = 'BTC-EUR'
        self.assertFalse(snapshot(discovery, series, 'b', T)['votes'])

    def test_gate_requires_prior_receipt_coverage_and_strict_majority(self):
        votes = {str(i): i < 10 for i in range(20)}
        s = dict(votes=votes, end=T, observedAt=T+10, sourceRevision='a')
        self.assertEqual(gate([s], 'z', T)['reason'], 'no_contemporaneous_snapshot')
        self.assertEqual(gate([s], 'z', T+11)['reason'], 'no_majority')
        self.assertEqual(gate([s], '0', T+11)['reason'], 'insufficient_coverage')
        votes['10'] = True
        self.assertEqual(gate([s], 'z', T+11)['reason'], 'passed')

    def test_accounts_shared_quotes_no_backfill_independent_capital_and_retry(self):
        s = {}
        discovery = dict(observedAt=iso(T), assets=[])
        def step(at, events, calls, bid='0.999'):
            def fetch(symbol):
                calls.append(symbol)
                return feed(at,bid)(symbol)
            update(s, discovery, {}, events, 'rev', at, lambda:at, fetch, advance)
        step(T, [signal(T-1)], [])
        self.assertEqual([a['netUSDT'] for a in s['summary'].values()], ['0']*3)
        s['snapshots'][-1]['votes'] = dict.fromkeys(FLOATING, True)
        calls = []
        step(T+1000, [signal(T+1000)], calls)
        self.assertEqual(calls, ['ALGO-USDT'])
        self.assertTrue(all(a['open']==1 for a in s['summary'].values()))
        e = dict(signal(T+2000), id='paypal-usd')
        step(T+2000, [e], [], bid='0.93')
        for arm in ARMS:
            a = s['accounts'][arm]
            self.assertEqual(len(a['closed']),1)
            self.assertEqual(a['decisions'][e['eventId']]['reason'],
                             'round_trip_cost_above_one_percent' if arm==ARMS[0] else 'usd_peg')
            self.assertEqual(s['summary'][arm]['netExBestAssetUSDT'], '0')
        step(T+3000,[e], [])
        self.assertTrue(all(a['closed']==1 for a in s['summary'].values()))

    def test_retired_control_arms_freeze_while_third_arm_continues(self):
        s = {}
        discovery = dict(observedAt=iso(T), assets=[])
        def step(at, events, retired=()):
            update(s, discovery, {}, events, 'rev', at, lambda:at, feed(at, '0.999'), advance, retired=retired)
        step(T, [signal(T-1)])
        s['snapshots'][-1]['votes'] = dict.fromkeys(FLOATING, True)
        step(T+1000, [signal(T+1000)])
        before = {a: copy.deepcopy(s['accounts'][a]) for a in ARMS[:2]}
        summary = copy.deepcopy({a: s['summary'][a] for a in ARMS[:2]})
        step(T+2000, [dict(signal(T+2000), eventId='later')], retired=ARMS[:2])
        for arm in ARMS[:2]:
            self.assertEqual(s['accounts'][arm], before[arm])
            self.assertEqual(s['summary'][arm], summary[arm])
            self.assertNotIn('later', s['accounts'][arm]['decisions'])
        self.assertIn('later', s['accounts'][ARMS[2]]['decisions'])
        self.assertEqual(s['asOf'], T+2000)


class ScanCounts(unittest.TestCase):
    def test_persistent_and_new_breakouts_are_distinct(self):
        from top100_runner_breadth import scan_coverage
        row = dict(id='algorand',rank=70,candidateStatus='market_verified',fresh=True,
                   metrics=dict(priceUsd=1,volume24hUsd=0),emerging='watchlist_liquidity_unknown',
                   intervals=dict(market=signal()['market']))
        scan = dict(observedAt=iso(T),assets=[row])
        counts = scan_coverage(scan, [signal(T-1)], {}, 'revision')
        self.assertEqual((counts['freshPriceAnd24hVolume'],counts['breakoutCondition'],counts['newBreakoutEvents']), (1,1,0))
        counts = scan_coverage(scan,[signal()],{str(T):dict(entryProbeStarted=True,status='skipped')},'revision')
        self.assertEqual((counts['entryProbeStarted'],counts['entryBookReturned'],counts['paperEntries']), (1,0,0))


class RunnerV2Test(unittest.TestCase):
    def run_pair(self, rising, bid):
        study = {'startedAt': T-10000}
        calls = []
        def step(at, events):
            def fetch(symbol):
                calls.append(symbol)
                return feed(at, bid)(symbol)
            update(study, dict(observedAt=iso(at), assets=[]), {}, events, 'r', at,
                   lambda: at, fetch, advance)
        step(T, [])
        study['snapshots'][-1]['votes'] = {str(i): i < rising for i in range(20)}
        events = [signal(T-1), signal(T+1000)]
        step(T+1000, events)
        self.assertEqual(calls, ['ALGO-USDT'])
        arms = study['runnerV2']['accounts']
        for account in arms.values():
            self.assertNotIn(str(T-1), account['decisions'])
        step(T+2000, events)
        self.assertEqual(len(calls), 2)
        return [len(a['positions']) for a in arms.values()]

    def test_isolated_cost_and_breadth(self):
        self.assertEqual(self.run_pair(11, '0.999'), [1,0,1,0])
        self.assertEqual(self.run_pair(12, '0.998'), [1,1,0,0])
        self.assertEqual(self.run_pair(11, '0.998'), [1,0,0,0])
        self.assertEqual(self.run_pair(12, '0.999'), [1,1,1,1])

    def test_cached_entry_before_last_fill_rejected(self):
        state = dict(startedAt=T, cashUSDT="1000", positions={}, closed=[], decisions={},
                     lastFillMs=T+100)
        advance(state, [signal(T)], T+200, feed(T+50), lambda: T+200, chronological=True)
        self.assertEqual(state['decisions'][str(T)]['reason'], 'book_before_last_fill')
        self.assertFalse(state['positions'])
        self.assertEqual(state['cashUSDT'], '1000')

    def test_existing_study_starts_new_cohort_without_backfill(self):
        study = dict(startedAt=T-5000)
        scan = dict(observedAt=iso(T), assets=[])
        update(study, scan, {}, [signal(T-1)], 'rev', T, lambda:T, feed(T), advance)
        self.assertEqual(study['summary']['original']['open'], 1)
        self.assertEqual(study['runnerV2']['startedAt'], T)
        self.assertTrue(all(not a['decisions'] for a in study['runnerV2']['accounts'].values()))
        study['snapshots'][-1]['votes'] = dict.fromkeys(FLOATING, True)
        update(study, scan, {}, [signal(T+1000)], 'rev', T+1000, lambda:T+1000, feed(T+1000), advance)
        update(study, scan, {}, [], 'rev', T+2000, lambda:T+2000, feed(T+2000,'0.93'), advance)
        for report in study['runnerV2']['summary'].values():
            self.assertEqual(report['closed'], 1)
            self.assertEqual(report['open'], 0)
            self.assertLess(float(report['netUSDT']), 0)


class FeeComparison(unittest.TestCase):
    def setUp(self):
        self.s = {}
        self.step(T)
        self.s['snapshots'][-1]['votes'] = dict.fromkeys(FLOATING, True)

    def step(self, at, events=(), bid='0.999'):
        def moving_book(symbol):
            from fractions import Fraction
            spec, book = feed(at,bid)(symbol)
            book['asks'][0][0] = format(float(Fraction(bid)+Fraction('0.001')), '.3f')
            return spec, book
        update(self.s, dict(observedAt=iso(at), assets=[]), {}, events, 'r', at,
               lambda:at, moving_book, advance)
        return self.s['runnerFees']['accounts']

    def test_fee_gate_and_original(self):
        a = self.step(T+1000, [signal(T+1000)], '0.998')
        self.assertEqual(len(a['lowFee']['positions']), 1)
        self.assertFalse(a['lowFeeStrict']['positions'])
        self.assertEqual(self.s['runnerV2']['accounts']['control']['feeBpsPerSide'], '20')
        self.assertFalse(self.s['runnerV2']['accounts']['cost50']['positions'])
        self.assertEqual(len(a['makerEntry']['pending']), 1)
        self.assertEqual(a['makerEntry']['cashUSDT'], '1000')

    def test_maker_touch_not_fill_then_cross_and_stop(self):
        from fractions import Fraction as F
        a = self.step(T+1000, [signal(T+1000)])
        self.assertEqual(len(a['lowFeeStrict']['positions']), 1)
        self.step(T+2000, bid='0.998')
        m = a['makerEntry']
        self.assertFalse(m['positions'])
        # A newer fill on a different market cannot invalidate reserved funds.
        m['lastFillMs'] = T+3001
        self.step(T+3000, bid='0.997')
        self.assertEqual(m['lastFillMs'], T+3001)
        self.assertFalse(m['pending'])
        p = m['positions']['ALGO-USDT']
        self.assertEqual(p['entryAt'], T+3000)
        q = p['entryQuote']
        self.assertEqual(F(q['buyFeeBase']), F(q['buyBase'])*F('0.0008'))
        self.step(T+4000, bid='0.90')
        for k,b in a.items():
            t, = b['closed']
            self.assertEqual(F(t['netPnlUSDT']), F(t['sellBase'])*F('0.90')*F('0.999')-F(t['costUSDT']))
            self.assertEqual(F(b['cashUSDT']), 1000+F(t['netPnlUSDT']))
        t, = self.s['runnerV2']['accounts']['control']['closed']
        self.assertEqual(F(t['netPnlUSDT']), F(t['sellBase'])*F('0.90')*F('0.998')-F(t['costUSDT']))

    def test_expiry_without_fill_or_fee(self):
        m = self.step(T+1000, [signal(T+1000)])['makerEntry']
        self.step(T+602000, bid='0.94')
        self.assertFalse(m['positions'] or m['pending'] or m['closed'])
        self.assertEqual(m['cashUSDT'], '1000')
        self.assertEqual(m['decisions'][str(T+1000)]['status'], 'expired')
