from datetime import datetime, timezone
import unittest

from buyer_evidence import buyer_evidence


def iso(at):
    return datetime.fromtimestamp(at, timezone.utc).isoformat()


ROW = dict(created=iso(1000), pool='P'*44, mint='M'*44, quote='Q'*44)


def trade(i, sender, at=1020, amount='10', sell=False):
    a, b = (ROW['mint'], ROW['quote']) if sell else (ROW['quote'], ROW['mint'])
    return dict(id=str(i), attributes=dict(block_timestamp=iso(at), tx_from_address=sender*44,
                from_token_address=a, to_token_address=b, from_token_amount=amount,
                to_token_amount=amount))


class BuyerEvidenceTest(unittest.TestCase):
    def evaluate(self, rows, at=1320):
        return buyer_evidence(ROW, lambda url, age: dict(data=rows), at)

    def test_sells_net_out_duplicate_trade_and_postwindow_buy(self):
        buys = [trade(i, ch) for i, ch in enumerate('ABCDE')]
        after = trade(6, 'F', at=1300, amount='200')
        r = self.evaluate(buys + [buys[0], trade(5, 'A', sell=True), after])
        self.assertEqual((r['status'], r['netBuyers'], r['topBuyerShare']), ('pass', 4, .25))
        self.assertEqual(r['fundingStatus'], 'unknown')

    def test_concentrated_buyers(self):
        rows = [trade(i, ch) for i, ch in enumerate('ABCDE')]
        r = self.evaluate(rows + [trade(6, 'A', amount='1000'), trade(7, 'F', at=1301)])
        self.assertEqual(r['status'], 'reject')

    def test_missing_or_truncated_data(self):
        rows = [trade(i, 'A') for i in range(299)] + [trade(300, 'B', at=1301)]
        self.assertEqual(self.evaluate(rows)['reason'], 'truncatedWindow')
        self.assertEqual(self.evaluate(rows[:1])['reason'], 'windowEndUnconfirmed')
        self.assertEqual(self.evaluate([], 1299)['reason'], 'windowOpen')
        self.assertEqual(self.evaluate([trade(1, 'A'), trade(1, 'B')])['reason'], 'conflictingTrade')
        self.assertEqual(self.evaluate([trade(1, 'A', at=1500)])['reason'], 'windowEndUnconfirmed')
        self.assertEqual(self.evaluate([trade(1, 'A', amount='NaN')])['status'], 'unknown')

class ProspectiveBuyerTest(unittest.TestCase):
    def setUp(self):
        from buyer_evidence import BuyerWindow
        self.window = BuyerWindow()
        self.rows = [trade(i, 'ABCD'[i % 4], at=1000+i/2) for i in range(610)]

    def take(self, rows, at):
        return self.window.observe(ROW, lambda *args: dict(data=rows), at)

    def test_overlap_recovers_capped_final_page_without_duplicating_swaps(self):
        self.take(self.rows[:220], 1120)
        self.take(self.rows[120:420], 1220)
        result = self.take(self.rows[310:610], 1320)
        self.assertEqual((result['status'], result['observedTrades'], result['netBuyers'],
                          result['snapshotCount']), ('pass', 600, 4, 3))

    def test_gap_cannot_be_bridged_by_time_proximity(self):
        self.take(self.rows[:219], 1120)
        result = self.take(self.rows[310:610], 1320)
        self.assertEqual(result['reason'], 'snapshotGap')
        self.assertIsNone(result['netBuyers'])

    def test_shared_id_at_cutoff_and_unanchored_first_page_are_insufficient(self):
        self.take(self.rows[:201], 1120)
        result = self.take(self.rows[200:500], 1260)
        self.assertFalse(result['anchoredAtLaunch'])
        self.assertEqual(self.take(self.rows[310:610], 1320)['reason'], 'snapshotGap')
        self.setUp()
        self.take(self.rows[:300], 1150)
        self.take(self.rows[120:420], 1220)
        self.assertEqual(self.take(self.rows[310:610], 1320)['reason'], 'truncatedWindow')

    def test_conflicting_trade_or_revision_is_unknown(self):
        for changed in ([trade(121, 'A', at=1060.5)], []):
            self.setUp()
            self.take(self.rows[:220], 1120)
            rows = self.rows[120:121] + changed + self.rows[122:420]
            self.assertEqual(self.take(rows, 1220)['reason'], 'conflictingTrade')
            self.assertEqual(self.take(self.rows[310:610], 1320)['reason'], 'conflictingTrade')


class BuyerFeedTest(unittest.TestCase):
    def test_cooldown_shared_between_optional_and_mature_observations(self):
        from buyer_evidence import BuyerFeed, BuyerWindow
        from urllib.error import HTTPError

        clock = [1120]
        calls = []
        def read(url, age):
            calls.append(clock[0])
            if len(calls) == 1:
                raise HTTPError(url, 429, 'Too Many Requests', {'Retry-After': '195'}, None)
            return {'data': []}

        feed = BuyerFeed(read, lambda: clock[0])
        window = BuyerWindow()
        extra = window.observe(ROW, lambda u, a: feed.fetch(u, a, 1128), clock[0])
        self.assertEqual((extra['reason'], extra['retryAt']), ('rateLimited', 1315))
        clock[0] = 1300
        self.assertEqual(window.observe(ROW, feed.fetch, clock[0])['reason'], 'rateLimitCooldown')
        self.assertEqual(calls, [1120])
        clock[0] = 1316
        self.assertEqual(window.observe(ROW, feed.fetch, clock[0])['reason'], 'windowEndUnconfirmed')

    def test_cache_repetition_preserves_counts_but_cannot_bridge_a_gap(self):
        from buyer_evidence import BuyerWindow
        first = [trade(i, 'ABCD'[i%4]) for i in range(100)]
        last = [trade(i,'A',at=1300) for i in range(1000,1300)]
        window = BuyerWindow()
        for at in [1120,1140,1160]:
            r = window.observe(ROW, lambda *args: {'data':first}, at)
            self.assertEqual(r['repeatedPage'], at != 1120)
        final = window.observe(ROW, lambda *args: {'data':last}, 1320)
        self.assertEqual((final['reason'], final['gapSeconds']), ('snapshotGap', 280))

    def test_late_optional_fetch_cannot_delay_or_enter_the_ledger(self):
        from buyer_evidence import BuyerFeed, BuyerWindow
        from threading import Event
        from time import monotonic
        release = Event()
        def stalled(url, age):
            release.wait(5)
            return {'data': [trade(1,'A')]}

        feed = BuyerFeed(stalled, monotonic)
        window = BuyerWindow()
        try:
            end = monotonic() + 0.05
            extra = window.observe(ROW, lambda u, a: feed.fetch(u, a, end), 1120)
            self.assertEqual(extra['reason'], 'captureDeadline')
            self.assertEqual(window.observe(ROW, feed.fetch, 1300)['reason'], 'captureStillPending')
        finally:
            release.set()
        feed.inflight.result(timeout=2)
        self.assertEqual(window.pages, 0)
