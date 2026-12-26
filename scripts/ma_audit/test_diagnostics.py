import unittest
from diagnostics import compare, balances


class Diagnostics(unittest.TestCase):
    trade = dict(venue='X', version='A', symbol='ABC', side='short', signal_id='1',
                 signal_time='2026-02-01T10:00Z', window_end='2026-02-02T10:00Z',
                 entry_time='2026-02-01T10:01Z', entry=100, amount=20, fees=1, funding=0, net=1)
    account = dict(branch='a', initial_usdt=100, equity_usdt=105, total_net_usdt=5,
                   observed_ms=1700000000000, warnings=[])

    def test_strict_identity(self):
        for k, v in [('venue','Y'), ('version','B'), ('symbol','DEF'), ('side','long'),
                     ('signal_id','2'), ('signal_time','2026-02-01T09:00Z'),
                     ('window_end','2026-02-02T11:00Z')]:
            r = compare([self.trade], [dict(self.trade, **{k:v})])
            self.assertEqual((r['status'], r['matched']), ('open', 0))
            self.assertEqual(len(r['missing_from_paper']), 1)
            self.assertEqual(len(r['missing_from_model']), 1)

    def test_adverse_short(self):
        r = compare([self.trade], [dict(self.trade, entry=99)])
        self.assertAlmostEqual(r['deltas'][0]['adverse_bp'], 100)

    def test_duplicate(self):
        with self.assertRaises(ValueError):
            compare([self.trade]*2, [])

    def check_row(self, **kw):
        return balances(dict(accounts=[dict(self.account, **kw)], legacy=[],
                             as_of_ms=1700000000000))[0]['issues']

    def test_equity(self):
        self.assertEqual(self.check_row(), [])
        self.assertIn('balance_mismatch', self.check_row(equity_usdt=103))
        self.assertIn('incomplete', self.check_row(total_net_usdt=None))
        self.assertIn('ambiguous_net', self.check_row(warnings=['funding_gaps']))
        with self.assertRaises(ValueError):
            self.check_row(total_net_usdt=float('nan'))

    def test_stale(self):
        self.assertIn('stale', self.check_row(observed_ms=1699900000000))
        self.assertIn('future_snapshot', self.check_row(observed_ms=1700000000001))

    def test_duplicate_account(self):
        with self.assertRaises(ValueError):
            balances(dict(accounts=[self.account], legacy=[self.account], as_of_ms=1700000000000))
