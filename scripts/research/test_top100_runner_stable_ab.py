"""Integration checks with the runner's actual depth, lot, fee and exit models."""
import copy
import json
from collections import Counter
from datetime import datetime, timezone
from fractions import Fraction
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from top100_runner_paper import advance, write_stable_ab
from top100_runner_stable_ab import update


T = 1_800_000_000_000
POOL = [('usd-coin', 'USDC'), ('bitcoin', 'BTC'), ('ethereum', 'ETH'),
        ('ripple', 'XRP'), ('solana', 'SOL')]


def breakout(seq, asset, ticker, at):
    return dict(type='breakout', rank=30, id=asset, eventId=str(seq),
                detectedAt=datetime.fromtimestamp(at / 1000, timezone.utc).isoformat(),
                marketStatus='verified', market=dict(exchange='okx', symbol=ticker+'-USDT',
                                                      base=ticker, quote='USDT'))


class StablePair(unittest.TestCase):
    def setUp(self):
        self.state = {}
        self.now = T
        self.prices = {}
        self.calls = Counter()

    def book(self, symbol):
        self.calls[symbol] += 1
        bid, ask = self.prices.get(symbol, ('0.999', '1'))
        return (dict(instType='SPOT', state='live', instId=symbol, baseCcy=symbol.split('-')[0],
                     quoteCcy='USDT', tickSz='0.001', lotSz='0.001', minSz='1'),
                dict(ts=str(self.now), bids=[[bid, '1000']], asks=[[ask, '1000']]))

    def step(self, delta_ms, events):
        self.now = T + delta_ms
        self.calls.clear()
        return update(self.state, events, self.now, self.book, lambda: self.now, advance)

    def test_exact_common_fills_fees_and_exit_net(self):
        self.step(0, [breakout(1, 'bitcoin', 'BTC', T)])
        self.assertEqual(self.calls['BTC-USDT'], 1)
        books = self.state['accounts']
        for name in ('baseline', 'excludeUsdStablecoins'):
            account = books[name]
            self.assertEqual(Fraction(account['cashUSDT']), 900)
            p = account['positions']['BTC-USDT']
            self.assertEqual(Fraction(p['sellBase']), Fraction('99.8'))
        self.prices['BTC-USDT'] = ('0.950', '0.951')
        self.step(60_000, [])
        self.assertEqual(self.calls['BTC-USDT'], 1)
        expected = Fraction('99.8') * Fraction('.95') * Fraction('.998') - 100
        for account in self.state['accounts'].values():
            trade, = account['closed']
            self.assertEqual(trade['reason'], 'stop')
            self.assertEqual(Fraction(trade['netPnlUSDT']), expected)
            self.assertEqual(Fraction(account['cashUSDT']), 1000 + expected)

    def test_same_batch_retry_does_not_move_cash_or_duplicate_decisions(self):
        events = [breakout(1, 'usd-coin', 'USDC', T), breakout(2, 'bitcoin', 'BTC', T)]
        first = self.step(0, events)
        pre = copy.deepcopy(self.state)
        second = self.step(0, list(reversed(events)))
        self.assertEqual(pre, self.state)
        self.assertEqual(first, second)
        self.step(60_000, events)
        for arm, acct in self.state['accounts'].items():
            self.assertEqual(len(acct['positions']), 2 if arm == 'baseline' else 1)
            self.assertEqual(acct['closed'], [])
            self.assertEqual(Fraction(acct['cashUSDT']), Fraction(pre['accounts'][arm]['cashUSDT']))

    def test_expanded_canonical_peg_list_only_and_no_preadmission(self):
        events = [breakout(1, 'gemini-dollar', 'GUSD', T),
                  breakout(2, 'algorand', 'ALGO', T),
                  breakout(3, 'solana', 'SOL', T-1),
                  breakout(4, 'ripple', 'XRP', T+60_000)]
        self.step(0, events)
        a,b = [self.state['accounts'][k] for k in ('baseline','excludeUsdStablecoins')]
        self.assertEqual(set(a['positions']), {'GUSD-USDT','ALGO-USDT'})
        self.assertEqual(set(b['positions']), {'ALGO-USDT'})
        self.assertEqual(b['decisions']['1']['status'], 'skipped')

    def seed_full(self):
        events = [breakout(i, asset, ticker, T) for i, (asset,ticker) in enumerate(POOL)]
        self.step(0, events)
        books = self.state['accounts']
        self.assertEqual(len(books['baseline']['positions']), 5)
        self.assertEqual(len(books['excludeUsdStablecoins']['positions']), 4)

    def test_still_occupied_slot_displaces_only_one_same_signal(self):
        self.seed_full()
        events = [breakout(6, 'dogecoin', 'DOGE', T+60_000),
                  breakout(7, 'cardano', 'ADA', T+60_000)]
        report = self.step(60_000, events)
        a,b = [self.state['accounts'][k] for k in ('baseline','excludeUsdStablecoins')]
        self.assertEqual(a['decisions']['6']['reason'], 'portfolio_limit')
        self.assertEqual(b['decisions']['6']['status'], 'paper_entry')
        self.assertEqual(a['decisions']['7']['reason'], 'portfolio_limit')
        self.assertEqual(b['decisions']['7']['reason'], 'portfolio_limit')
        self.assertEqual(self.calls['DOGE-USDT'], 1)
        self.assertEqual(self.calls['ADA-USDT'], 0)
        row, = report['replacements']
        self.assertEqual((row['eventId'], row['asset'], row['status']), ('6', 'dogecoin', 'open'))
        held, = row['baselineStableHoldings']
        self.assertEqual(held['eventId'], '0')
        self.assertEqual(held['asset'], 'usd-coin')
        attributable = report['attribution']
        self.assertEqual(attributable['replacementCount'], 1)
        self.assertEqual(attributable['closedReplacementCount'], 0)
        self.assertIsNone(row['realizedNetUSDT'])
        self.prices['DOGE-USDT'] = ('0.950', '0.951')
        self.prices['USDC-USDT'] = ('0.950', '0.951')
        later = self.step(120_000, events)
        closed, = later['replacements']
        expected = Fraction('99.8') * Fraction('.95') * Fraction('.998') - 100
        self.assertEqual(closed['baselineStableHoldings'], row['baselineStableHoldings'])
        self.assertEqual(Fraction(closed['realizedNetUSDT']), expected)
        self.assertEqual(Fraction(later['attribution']['realizedReplacementNetUSDT']), expected)

    def test_unavailable_or_expensive_depth_yields_no_replacement(self):
        self.seed_full()
        self.prices['DOGE-USDT'] = ('0.900', '1')
        report = self.step(60_000, [breakout(6, 'dogecoin', 'DOGE', T+60_000)])
        self.assertEqual(report['replacements'], [])
        filtered = self.state['accounts']['excludeUsdStablecoins']
        self.assertEqual(filtered['decisions']['6']['reason'], 'round_trip_cost_above_one_percent')
        self.assertEqual(Fraction(filtered['cashUSDT']), 600)

    def test_partial_or_mismatched_checkpoint_prevents_silent_restart(self):
        with TemporaryDirectory() as path:
            folder = Path(path)
            checkpoint = folder / 'top100-runner-stable-ab-state.json'
            report = folder / 'top100-runner-stable-ab.json'
            checkpoint.write_text(json.dumps({'sourceRevision': 'source-a'}))
            with self.assertRaisesRegex(ValueError, 'checkpoint'):
                write_stable_ab(folder, [], {}, 'source-b')
            report.write_text(json.dumps({'sourceRevision': 'other'}))
            with self.assertRaisesRegex(ValueError, 'disagree'):
                write_stable_ab(folder, [], {}, 'source-b')

    def test_peg_exit_before_candidate_does_not_create_replacement(self):
        self.seed_full()
        self.prices['USDC-USDT'] = ('0.930','0.931')
        report = self.step(60_000, [breakout(6, 'dogecoin','DOGE', T+60_000)])
        self.assertEqual(report['replacements'], [])
        a,b = [self.state['accounts'][k] for k in ('baseline','excludeUsdStablecoins')]
        self.assertEqual(a['closed'][0]['asset'], 'usd-coin')
        self.assertEqual(a['decisions']['6']['status'], 'paper_entry')
        self.assertEqual(b['decisions']['6']['status'], 'paper_entry')
        self.assertEqual(self.calls['DOGE-USDT'], 1)


if __name__ == '__main__':
    unittest.main()
