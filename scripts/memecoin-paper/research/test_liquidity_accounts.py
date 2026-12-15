import unittest

from liquidity_accounts import ARMS, Book
from meme_paper_account import FEE, SIZE, START, UNIT


class LiquidityAccountTest(unittest.TestCase):
    def setUp(self):
        self.book = Book()

    def enter(self, status='pass'):
        return self.book.enter('mint', 100, SIZE, status, 100)

    def test_matched_entries_delayed_liquidity_exit_and_time_baseline(self):
        self.assertEqual(len(self.enter()), 4)
        signal = self.book.observe('mint', SIZE*8//10, 160)
        self.assertEqual({e['arm'] for e in signal}, {'combined', 'liquidity'})
        self.assertTrue(all(e['event'] == 'exitSignal' for e in signal))
        self.assertEqual(self.book.observe('mint', SIZE, 160), [])
        fills = self.book.observe('mint', SIZE*9//10, 220)
        self.assertEqual({e['netRaw'] for e in fills}, {-SIZE//10-2*FEE})
        self.assertEqual(len(self.book.observe('mint', SIZE, 700)), 2)
        self.assertTrue(all((e['signalAt'], e['signalBidRaw'], e['quoteDelaySeconds'])
                            == (160, SIZE*8//10, 60) for e in fills))
        stats = self.book.summary()
        self.assertFalse(self.book.active('mint'))
        self.assertEqual(stats['liquidity']['netUsdc'], -2.1)
        self.assertEqual(stats['baseline']['netUsdc'], -.1)
        self.assertEqual(stats['liquidity']['observedMaxDrawdownUsdc'], 4.1)

    def test_no_route_not_provider_errors_and_pending_exit_quote_gap(self):
        self.enter()
        for at, no_route in [(110,True), (120,False), (130,True)]:
            events = self.book.observe('mint', None, at, no_route=no_route)
            self.assertFalse(any(e['event']=='exitSignal' for e in events))
        signals = self.book.observe('mint', None, 140, no_route=True)
        self.assertEqual(len([e for e in signals if e['event']=='exitSignal']), 2)
        self.book.observe('mint', None, 150)
        stats = self.book.summary()['liquidity']
        self.assertIsNone(stats['netUsdc'])
        self.assertEqual(stats['unavailableSalePositions'], 1)
        self.assertEqual(stats['realizedNetUsdc'], 0)
        self.assertEqual(stats['conservativeNetUsdc'], -20.05)
        fills = self.book.observe('mint', SIZE, 180)
        self.assertEqual(len(fills), 2)
        self.assertTrue(all(e['reason']=='twoMissingRoutes' for e in fills))
        self.assertTrue(all(e['signalBidRaw'] is None and e['quoteDelaySeconds'] == 40
                            for e in fills))

    def test_timed_exit_remains_first_signal_during_quote_gap(self):
        self.enter()
        for at in (699, 710):
            self.book.observe('mint', None, at, no_route=True)
        for event in self.book.observe('mint', None, 821):
            self.assertEqual((event['reason'], event['signalAt'], event['waitedSeconds']),
                             ('time', 700, 121))
            self.assertIsNone(event['creditRaw'])

    def test_expiry_never_credits_a_late_quote(self):
        self.enter()
        self.book.observe('mint', None, 700)
        self.book.observe('mint', 5*SIZE, 821)
        self.assertFalse(self.book.active('mint'))
        for report in self.book.summary().values():
            self.assertEqual(report['unresolved'], 1)
            self.assertEqual(report['realizedNetUsdc'], 0)
            self.assertEqual(report['conservativeNetUsdc'], -(SIZE+FEE)/UNIT)

    def test_filter_results_and_cost_rejection(self):
        for status in ('unknown','reject'):
            book = Book()
            events = book.enter('mint', 100, SIZE, status, 100)
            reasons = {e['arm']:e.get('reason') for e in events}
            self.assertEqual(reasons, dict(baseline=None, liquidity=None,
                                          buyer='buyer_'+status, combined='buyer_'+status))
        self.assertTrue(all(e['event']=='entrySkipped' for e in
                            self.book.enter('mint', 100, SIZE*94//100, 'pass', 0)))

    def test_common_stop_target_delay_fees_and_capital_limit(self):
        for mark, reason in [(SIZE//2, 'stop'), (4*SIZE, 'target')]:
            book = Book()
            book.enter('mint', 100, SIZE, 'pass', 100)
            self.assertEqual({e['reason'] for e in book.observe('mint', mark, 110)}, {reason})
            self.assertEqual({e['netRaw'] for e in book.observe('mint', SIZE, 120)}, {-2*FEE})
        affordable = START//(SIZE+FEE)
        for i in range(affordable+1):
            events = self.book.enter(str(i), 100, SIZE, 'pass', i)
        self.assertTrue(all(e['reason']=='capital' for e in events))
        for arm in ARMS:
            self.assertEqual(self.book.summary()[arm]['entries'], affordable)


if __name__ == '__main__':
    unittest.main()
