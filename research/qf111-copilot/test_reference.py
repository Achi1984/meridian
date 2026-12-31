import copy
from decimal import Decimal as D
import unittest

from reference import compare


def book(bid, ask, bid_sizes=None, ask_sizes=None):
    bid_sizes = bid_sizes or [2] * 20
    ask_sizes = ask_sizes or [2] * 20
    return {
        'bids': [[bid - i, bid_sizes[i]] for i in range(20)],
        'asks': [[ask + i, ask_sizes[i]] for i in range(20)],
    }


class ExitComparison(unittest.TestCase):
    def test_long_uses_bids_and_depth_once(self):
        early = book(99, 101)
        late = book(101, 103, bid_sizes=[1] + [2] * 19)
        result = compare(1, 3100, 100, 100, 10, '.0007', early, late)
        self.assertEqual(result, dict(
            contracts=3, early_gross=D('2960'), late_gross=D('3010'),
            early_net=D('-44.1720'), late_net=D('5.7930'),
            difference=D('-49.9650')))

    def test_short_uses_asks_and_depth_once(self):
        early = book(99, 101)
        late = book(97, 99, ask_sizes=[1] + [2] * 19)
        result = compare(-1, 3100, 100, 100, 10, '.0007', early, late)
        self.assertEqual(result, dict(
            contracts=3, early_gross=D('3040'), late_gross=D('2990'),
            early_net=D('-44.2280'), late_net=D('5.8070'),
            difference=D('-50.0350')))

    def test_depth_adjusted_entry_is_charged_once(self):
        long = compare(1, 3100, 100, 101, 10, '.0007',
                       book(99, 101), book(101, 103, bid_sizes=[1] + [2] * 19))
        short = compare(-1, 3100, 100, 101, 10, '.0007',
                        book(99, 101), book(97, 99, ask_sizes=[1] + [2] * 19))
        self.assertEqual((long['contracts'], long['early_net'], long['late_net'],
                          long['difference']),
                         (3, D('-74.1930'), D('-24.2280'), D('-49.9650')))
        self.assertEqual((short['contracts'], short['early_net'], short['late_net'],
                          short['difference']),
                         (3, D('-14.2490'), D('35.7860'), D('-50.0350')))

    def test_reverse_and_equal_comparisons(self):
        for side in (1, -1):
            low, high = book(98, 99), book(101, 102)
            a = compare(side, 305, 100, 99, 1, '.0008', low, high)
            b = compare(side, 305, 100, 99, 1, '.0008', high, low)
            same = compare(side, 305, 100, 99, 1, '.0008', low, low)
            self.assertEqual(a['contracts'], 3)
            self.assertEqual(a['difference'], -b['difference'])
            self.assertEqual(same['difference'], 0)
            self.assertEqual(a['difference'] > 0, side == -1)

    def test_cannot_compare_partial_or_invalid_books(self):
        valid = book(99, 101)
        bad_books = []
        short = copy.deepcopy(valid)
        short['bids'].pop()
        bad_books.append(short)
        fractional = copy.deepcopy(valid)
        fractional['asks'][0][1] = '0.5'
        bad_books.append(fractional)
        crossed = copy.deepcopy(valid)
        crossed['bids'][0][0] = 101
        bad_books.append(crossed)
        unordered = copy.deepcopy(valid)
        unordered['asks'][1][0] = 101
        bad_books.append(unordered)
        unordered_bids = copy.deepcopy(valid)
        unordered_bids['bids'][1][0] = 99
        bad_books.append(unordered_bids)
        insufficient = book(99, 101, [1] * 20, [1] * 20)
        for side in (1, -1):
            for bad in bad_books:
                for early, late in ((bad, valid), (valid, bad)):
                    with self.subTest(side=side, bad=bad, early=early):
                        with self.assertRaises(ValueError):
                            compare(side, 300, 100, 100, 1, '.0008', early, late)
            with self.assertRaisesRegex(ValueError, 'insufficient depth'):
                compare(side, 2100, 100, 100, 1, '.0008', valid, insufficient)

    def test_entry_size_and_input_validation(self):
        valid = book(99, 101)
        for args in [
            (True, 300, 100, 100, 1, 0),
            (1, 99, 100, 100, 1, 0),
            (1, 300, 100, 101, 1, 0),
            (1, 300, 100, 100, 0, 0),
            (1, 300, 100, 100, 1, '-0.1'),
            (1, 300, 100, 100, 1, 'NaN'),
        ]:
            with self.subTest(args=args), self.assertRaises(ValueError):
                compare(*args, valid, valid)


if __name__ == '__main__':
    unittest.main()
