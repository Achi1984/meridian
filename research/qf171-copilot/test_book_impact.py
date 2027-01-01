"""Synthetic, offline cross-check of QF111 book impact and QF121 sizing."""

from decimal import Decimal as D
from pathlib import Path
import sys
import unittest

RESEARCH = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RESEARCH / 'qf111'))
sys.path.insert(0, str(RESEARCH / 'qf121'))
from quotes import MIN, compare_quotes
from opportunity import evaluate


T = 2 * MIN


def book(request, best_bid):
    bid = D(best_bid)
    ask = bid + 1
    sizes = [2, 3] + [1] * 18
    levels = lambda best, sign: [[str(best + sign * i), str(n)]
                                 for i, n in enumerate(sizes)]
    quote = dict(request=request, asof=request + 1, received=request + 2,
                 bids={'levels': levels(bid, -1)},
                 asks={'levels': levels(ask, 1)})
    return dict(schema=1, ms=request // MIN * MIN, start=request,
                obs={'WLD:book': quote, 'ALGO:book': quote})


def reference(levels, contracts, unit, fee, side):
    """Expand contracts independently; fixed hand values anchor the formulas."""
    prices = [D(price) for price, size in levels for _ in range(int(size))]
    if len(prices) < contracts:
        return None
    chosen = prices[:contracts]
    best = prices[0]
    notional = sum(chosen) * unit
    vwap = sum(chosen) / contracts
    impact = side * (best * contracts * unit - notional)
    return dict(vwap=vwap, notional=notional, impact=impact,
                impact_bp=impact / (best * contracts * unit) * 10000,
                fee=notional * fee, net=side * notional - notional * fee)


class BookImpactTest(unittest.TestCase):
    def setUp(self):
        self.early = book(T + 5, '100')
        self.late = book(T + 2 * MIN + 5, '90')
        self.books = [self.early, self.late]

    def test_long_short_and_contract_units_against_reference(self):
        for arm, side, unit, fee in (
                ('WLD', 1, D(1), D('.0008')),
                ('WLD', -1, D(1), D('.0008')),
                ('ALGO-120', 1, D(10), D('.0007')),
                ('ALGO-240', 1, D(10), D('.0007'))):
            with self.subTest(arm=arm, side=side):
                result = compare_quotes(self.books, arm, side, 4, T, T + 2 * MIN)['strict']
                self.assertEqual(result['status'], 'paired')
                asset = 'WLD' if arm == 'WLD' else 'ALGO'
                key = 'bids' if side == 1 else 'asks'
                expected = []
                for label, raw in (('early', self.early), ('late', self.late)):
                    quote = result[label]
                    ref = reference(raw['obs'][asset + ':book'][key]['levels'],
                                    4, unit, fee, side)
                    expected.append(ref)
                    self.assertEqual(quote['side'], key)
                    for field in ('vwap', 'notional', 'impact_bp', 'fee', 'net'):
                        self.assertAlmostEqual(quote[field], float(ref[field]))
                    best = D(raw['obs'][asset + ':book'][key]['levels'][0][0])
                    impact_usdt = side * (best * 4 * unit - D(str(quote['notional'])))
                    self.assertEqual(impact_usdt, ref['impact'])
                    self.assertIsNone(quote['fill'])
                    self.assertIsNone(quote['actual_slippage'])
                self.assertAlmostEqual(result['net_delta'],
                                       float(expected[0]['net'] - expected[1]['net']))

    def test_reference_hand_calculation(self):
        bids = self.early['obs']['WLD:book']['bids']['levels']
        asks = self.early['obs']['WLD:book']['asks']['levels']
        long = reference(bids, 4, D(1), D('.0008'), 1)
        short = reference(asks, 4, D(1), D('.0008'), -1)
        self.assertEqual((long['vwap'], long['notional'], long['impact'], long['impact_bp'],
                          long['fee'], long['net']),
                         (D('99.5'), D(398), D(2), D(50), D('.3184'), D('397.6816')))
        self.assertEqual((short['vwap'], short['notional'], short['impact'],
                          short['fee'], short['net']),
                         (D('101.5'), D(406), D(2), D('.3248'), D('-406.3248')))
        self.assertEqual(short['impact_bp'], D(2) / D(404) * 10000)

    def test_reservation_rounds_down_and_fees_are_once_per_leg(self):
        for side, early_net, late_net in ((1, '-2.6384', '-42.6064'),
                                          (-1, '-6.6448', '33.3872')):
            with self.subTest(side=side):
                trade = dict(arm='WLD', side=side, entry=100, exit_known=T + 2 * MIN)
                result = evaluate(self.books, trade, D('499.99'), T, T + 4 * MIN)['journal']['strict']
                self.assertEqual(result['status'], 'paired')
                self.assertEqual(result['early']['contracts'], 4)
                self.assertEqual(result['late']['contracts'], 4)
                self.assertAlmostEqual(result['early_net'], float(D(early_net)))
                self.assertAlmostEqual(result['late_net'], float(D(late_net)))
                self.assertAlmostEqual(result['net_delta'],
                                       float(D(early_net) - D(late_net)))

    def test_best_level_and_exact_total_depth(self):
        for side in (1, -1):
            for count in (2, 23):
                with self.subTest(side=side, contracts=count):
                    result = compare_quotes(self.books, 'WLD', side, count,
                                            T, T + 2 * MIN)['strict']
                    self.assertEqual(result['status'], 'paired')
                    key = 'bids' if side == 1 else 'asks'
                    ref = reference(self.early['obs']['WLD:book'][key]['levels'],
                                    count, D(1), D('.0008'), side)
                    self.assertAlmostEqual(result['early']['impact_bp'], float(ref['impact_bp']))
                    if count == 2:
                        self.assertEqual(result['early']['impact_bp'], 0)

    def test_sizing_at_lot_boundary_and_below_one_lot(self):
        trade = dict(arm='WLD', side=1, entry=100, exit_known=T + 2 * MIN)
        for nominal, status, contracts in ((D('499.99'), 'paired', 4),
                                           (D('500'), 'paired', 5),
                                           (D('99.99'), 'no_reserved_lot', None)):
            with self.subTest(nominal=nominal):
                result = evaluate(self.books, trade, nominal, T, T + 4 * MIN)['journal']['strict']
                self.assertEqual(result['status'], status)
                self.assertEqual(result['early'].get('contracts'), contracts)
                if contracts is None:
                    self.assertIsNone(result['net_delta'])

    def test_following_minute_is_diagnostic_only(self):
        early = T + 10
        late = T + 2 * MIN + 10
        books = [book(T + MIN + 5, '100'), book(T + 3 * MIN + 5, '90')]
        result = compare_quotes(books, 'WLD', 1, 4, early, late)
        self.assertEqual(result['strict']['status'], 'unavailable')
        self.assertEqual(result['strict']['early']['status'], 'no_book')
        self.assertIsNone(result['strict']['net_delta'])
        self.assertEqual(result['diagnostic']['status'], 'paired')

    def test_missing_depth_blocks_either_endpoint_without_fallback(self):
        for side in (1, -1):
            for insufficient in ('early', 'late'):
                with self.subTest(side=side, insufficient=insufficient):
                    first = book(T + 5, '100')
                    second = book(T + 2 * MIN + 5, '90')
                    chosen = first if insufficient == 'early' else second
                    key = 'bids' if side == 1 else 'asks'
                    levels = chosen['obs']['WLD:book'][key]['levels']
                    self.assertIsNone(reference(levels, 24, D(1), D('.0008'), side))
                    later_replacement = book(chosen['start'] + 10, '100')
                    other = second if insufficient == 'early' else first
                    other['obs']['WLD:book'][key]['levels'][0][1] = '24'
                    later_replacement['obs']['WLD:book'][key]['levels'][0][1] = '24'
                    result = compare_quotes([first, second, later_replacement], 'WLD',
                                            side, 24, T, T + 2 * MIN)['strict']
                    self.assertEqual(result[insufficient]['status'], 'insufficient_depth')
                    self.assertEqual(result['late' if insufficient == 'early' else 'early']['status'],
                                     'quoted')
                    self.assertEqual(result[insufficient]['missing_contracts'], 1)
                    self.assertEqual(result['status'], 'unavailable')
                    self.assertIsNone(result['net_delta'])
                    self.assertNotIn('vwap', result[insufficient])
                    trade = dict(arm='WLD', side=side, entry=100, exit_known=T + 2 * MIN)
                    evaluated = evaluate([first, second, later_replacement], trade,
                                         D('2400'), T, T + 4 * MIN)['journal']['strict']
                    self.assertEqual(evaluated['status'], 'unavailable')
                    for field in ('net_delta', 'early_net', 'late_net', 'late_minus_early'):
                        self.assertIsNone(evaluated[field])

    def test_invalid_or_missing_book_and_non_integer_contracts_block(self):
        broken = book(T + 5, '100')
        broken['obs']['WLD:book']['bids']['levels'].pop()
        for books, status in (([broken, self.late], 'invalid_book'),
                              ([self.late], 'no_book')):
            result = compare_quotes(books, 'WLD', 1, 4, T, T + 2 * MIN)['strict']
            self.assertEqual(result['early']['status'], status)
            self.assertEqual(result['status'], 'unavailable')
            self.assertIsNone(result['net_delta'])
        for contracts in (0, -1, 1.5, True):
            with self.subTest(contracts=contracts), self.assertRaises(ValueError):
                compare_quotes(self.books, 'WLD', 1, contracts, T, T + 2 * MIN)


if __name__ == '__main__':
    unittest.main()
