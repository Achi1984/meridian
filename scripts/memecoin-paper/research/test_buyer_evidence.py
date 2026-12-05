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
