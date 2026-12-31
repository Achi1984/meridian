import json
import unittest
from depth import assess


T = 600000


def row(delay=5):
    obs = {}
    for asset in ('ALGO', 'WLD'):
        obs[asset+':book'] = dict(request=T+delay, received=T+delay+3, asof=T+delay+1,
            asks={'levels': [[str(100+i), '2'] for i in range(20)]},
            bids={'levels': [[str(99-i), '2'] for i in range(20)]})
    return dict(schema=1, ms=T, start=T+1, obs=obs, quality=False)


def quote(rows, nominal=310., known=T+2):
    return assess(rows, 'WLD', 'entry', 1, known, nominal, 100.)


class TestDepth(unittest.TestCase):
    def test_strict_receipt(self):
        for known in (T-1, T+5, T+6, T+60001, None):
            self.assertEqual(quote([row()], known=known)['status'], 'no_book')
        good = quote([row(10), row(2), row()])
        self.assertEqual(good['request'], T+5)
        self.assertIsNone(good['fill'])
        self.assertIsNone(good['actual_slippage'])

    def test_no_retry_selection(self):
        for k, v in [('asof', T+2), ('asof', T+9), ('gap', 'network'),
                     ('received', T+60000), ('received', T+3)]:
            first = row()
            first['obs']['WLD:book'][k] = v
            self.assertEqual(quote([row(12), first])['status'], 'invalid_book')

    def test_whole_contracts(self):
        x = quote([row()])
        self.assertEqual((x['status'], x['side'], x['contracts'], x['notional']),
                         ('quoted', 'asks', 3, 301.))
        self.assertAlmostEqual(x['fee'], 301*.0008)
        self.assertAlmostEqual(x['adverse_bp'], 10000/300)
        self.assertEqual(quote([row()], 300)['status'], 'over_nominal')
        self.assertEqual(quote([row()], 99)['status'], 'below_lot')
        self.assertEqual(quote([row()], 4100)['status'], 'insufficient_depth')

    def test_asset_and_exit(self):
        for arm in ('ALGO-120', 'ALGO-240'):
            x = assess([row()], arm, 'entry', 1, T+2, 2050, 100)
            self.assertEqual((x['contracts'], x['unit'], x['fee']), (2, 10, 1.4))
            y = assess([row()], arm, 'exit', 1, T+2, 2050, 65, contracts=x['contracts'])
            self.assertEqual((y['side'], y['contracts'], y['notional']), ('bids', 2, 1980.))
            self.assertLess(y['adverse_bp'], 0)
        self.assertEqual(assess([row()], 'WLD', 'entry', -1, T+2, 100, 100)['side'], 'bids')
        self.assertEqual(assess([row()], 'WLD', 'exit', -1, T+2, 100, 100)['side'], 'asks')

    def test_corrupt_rows(self):
        for replacement in [['101','2'], ['99','0.5'], ['99','NaN'], ['99',True]]:
            bad = row()
            bad['obs']['WLD:book']['bids']['levels'][0] = replacement
            self.assertEqual(quote([bad])['status'], 'invalid_book')
        short = row()
        short['obs']['WLD:book']['asks']['levels'].pop()
        self.assertEqual(quote([short])['status'], 'invalid_book')
        self.assertEqual(quote([row(), short])['status'], 'invalid_book')
        json.dumps(quote([row()]), allow_nan=False)
