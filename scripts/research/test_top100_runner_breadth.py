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
