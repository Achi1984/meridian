import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

from btc_review import verify_balance
from m5_checkpoint import verify_checkpoint
from runner_review import reconcile
from test_runner_review import fixture


class M5Checkpoint(unittest.TestCase):
    def test_open_lot_is_not_a_closed_trade(self):
        account = dict(openSide=1, openNetUSDT=2, closed=1, realizedNetUSDT=-1,
                       equityUSDT=1001, fundingVerified=True, unverifiedFundingHours=[])
        trades = [dict(exitAt=5, netUSDT=-1),
                  dict(exitAt=None, netUSDT=2, side=1, lot=dict(qty=1, entry=5))]
        with self.assertRaises(ValueError):
            verify_balance(account, trades)
        self.assertEqual(verify_balance(account, trades, checkpoint=True)['realizedUSDT'], -1)
        for changes in [dict(equityUSDT=999), dict(openNetUSDT=0), dict(fundingVerified=False),
                        dict(openSide=-1), dict(closed=2)]:
            with self.assertRaises(ValueError):
                verify_balance({**account, **changes}, trades, checkpoint=True)
        for invalid in [trades[::-1], trades + trades[1:]]:
            with self.assertRaises(ValueError):
                verify_balance(account, invalid, checkpoint=True)

    def test_entry_mark_only_in_interim_mode(self):
        account, report = fixture()
        trade = account['positions']['X-USDT']
        del trade['lastExitQuote']
        trade['entryQuote'].update(netSaleQuote='99.8', sellFeeQuote='0.2')
        mark = report['marks']['X-USDT']
        mark.update(source='entry_round_trip', quoteAt=2, ageMs=3)
        with self.assertRaises(ValueError):
            reconcile(account, report, {})
        held, trades, _ = reconcile(account, report, {}, checkpoint=True)
        self.assertEqual((len(held), len(trades)), (1, 0))
        for field, value in [('source', 'full_size_exit'), ('quoteAt', 3), ('netUSDT', '99')]:
            before = mark[field]
            mark[field] = value
            with self.assertRaises(ValueError):
                reconcile(account, report, {}, checkpoint=True)
            mark[field] = before
        trade['lastExitAttempt'] = dict(at=3)
        with self.assertRaises(ValueError):
            reconcile(account, report, {}, checkpoint=True)

    def test_substituted_manifest(self):
        with TemporaryDirectory() as tmp:
            (Path(tmp) / 'manifest.json').write_text('{}')
            with self.assertRaisesRegex(ValueError, 'unexpected manifest'):
                verify_checkpoint(Path(tmp))
