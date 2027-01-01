import copy
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / 'qf111'), str(ROOT / 'qf101')]
from quotes import _quote
from depth import assess

from reference import close


T = 600000
BIDS = [(str(99 - i), (i % 3) + 1) for i in range(20)]
ASKS = [(str(100 + i), (i % 3) + 1) for i in range(20)]


def book(delay=5, bids=BIDS, asks=ASKS):
    sample = dict(request=T + delay, asof=T + delay + 1, received=T + delay + 2,
                  bids={'levels': [[p, str(n)] for p, n in bids]},
                  asks={'levels': [[p, str(n)] for p, n in asks]})
    return dict(schema=1, ms=T, start=T + 1,
                obs={'ALGO:book': copy.deepcopy(sample), 'WLD:book': copy.deepcopy(sample)})


class DepthReferenceTest(unittest.TestCase):
    def test_exact_hand_calculated_cash_flows(self):
        for arm, side, notional, fee, net in (
                ('ALGO-120', 1, 2950, 2.065, 2947.935),
                ('ALGO-240', 1, 2950, 2.065, 2947.935),
                ('WLD', 1, 295, .236, 294.764),
                ('WLD', -1, 302, .2416, -302.2416)):
            with self.subTest(arm=arm, side=side):
                result = close(arm, side, 3, BIDS, ASKS)
                self.assertEqual(float(result['notional']), notional)
                self.assertAlmostEqual(float(result['fee']), fee)
                self.assertAlmostEqual(float(result['net']), net)

    def test_against_existing_exit_calculations(self):
        for arm, side in (('ALGO-120', 1), ('ALGO-240', 1), ('WLD', 1), ('WLD', -1)):
            for count in (1, 2, 3, 4, 6, 39, 40, 41):
                with self.subTest(arm=arm, side=side, contracts=count):
                    expected = close(arm, side, count, BIDS, ASKS)
                    quote = _quote([book()], arm, side, count, T + 2, True)
                    assessed = assess([book()], arm, 'exit', side, T + 2, 10000, 100,
                                      contracts=count)
                    self.assertEqual(quote['side'], 'bids' if side == 1 else 'asks')
                    self.assertEqual(assessed['side'], quote['side'])
                    for actual in (quote, assessed):
                        self.assertEqual(actual['status'], expected['status'])
                        self.assertIsNone(actual['fill'])
                        if expected['status'] == 'quoted':
                            for key in ('notional', 'vwap', 'fee'):
                                self.assertAlmostEqual(actual[key], float(expected[key]))
                        else:
                            self.assertEqual(actual['missing_contracts'], expected['missing_contracts'])
                            self.assertNotIn('notional', actual)
                            self.assertNotIn('fee', actual)
                    if expected['status'] == 'quoted':
                        self.assertAlmostEqual(quote['net'], float(expected['net']))
                    else:
                        self.assertNotIn('net', quote)

    def test_first_post_receipt_same_minute_without_fallback(self):
        first, later = book(5), book(15)
        first['obs']['WLD:book']['bids']['levels'][0][1] = '0.5'
        for side in (1, -1):
            with self.subTest(side=side):
                result = _quote([later, first], 'WLD', side, 3, T + 2, True)
                self.assertEqual(result['status'], 'invalid_book')
                self.assertEqual(result['request'], T + 5)
        self.assertEqual(_quote([book(5)], 'WLD', 1, 1, T + 5, True)['status'], 'no_book')
        late = book(59998)
        self.assertEqual(_quote([late], 'WLD', 1, 1, T + 2, True)['status'], 'invalid_book')

    def test_decimal_prices_and_large_level(self):
        bids = [(f'{990-i/10:.4f}', n) for i, n in enumerate([2, 7] + [1]*18)]
        asks = [(f'{1000+i/10:.4f}', n) for i, n in enumerate([2, 7] + [1]*18)]
        for side in (1, -1):
            for count in (1, 2, 8, 9, 10, 27, 28):
                with self.subTest(side=side, count=count):
                    expected = close('WLD', side, count, bids, asks)
                    result = _quote([book(bids=bids, asks=asks)], 'WLD', side, count, T+2, True)
                    self.assertEqual(result['status'], expected['status'])
                    if result['status'] == 'quoted':
                        for key in ('notional', 'vwap', 'fee', 'net'):
                            self.assertAlmostEqual(result[key], float(expected[key]))
                    else:
                        self.assertEqual(result['missing_contracts'], expected['missing_contracts'])

    def test_one_contract_diagnostic_on_both_sides(self):
        for side in (1, -1):
            with self.subTest(side=side):
                strict = _quote([book()], 'WLD', side, 1, T + 2, True)
                diagnostic = _quote([book()], 'WLD', side, 1, T + 2, False)
                self.assertEqual(strict, diagnostic)
                self.assertEqual(strict['status'], 'quoted')

    def test_insufficient_first_book_is_not_replaced(self):
        for side, key, levels in ((1, 'bids', BIDS), (-1, 'asks', ASKS)):
            with self.subTest(side=side):
                first, later = book(5), book(15)
                first['obs']['WLD:book'][key]['levels'] = [[p, '1'] for p, _ in levels]
                result = _quote([later, first], 'WLD', side, 21, T + 2, True)
                self.assertEqual((result['status'], result['request'], result['missing_contracts']),
                                 ('insufficient_depth', T + 5, 1))

    def test_reference_rejects_fractional_contracts(self):
        for count in (0, -1, 1.5, True):
            with self.subTest(count=count), self.assertRaises(ValueError):
                close('WLD', 1, count, BIDS, ASKS)


if __name__ == '__main__':
    unittest.main()
