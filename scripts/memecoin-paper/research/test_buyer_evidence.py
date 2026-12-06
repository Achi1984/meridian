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
