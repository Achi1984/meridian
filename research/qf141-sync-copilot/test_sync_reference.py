"""Synthetic strict-minute cases; no market data, accounts or network access."""
from copy import deepcopy
import unittest

from sync_reference import MIN, first_book

T = 2 * MIN
KNOWN = T + 10


def model():
    return dict(source='fixture-1', ms=T, start=T+8,
                arms={'WLD': dict(received=KNOWN),
                      'ALGO-120': dict(received=KNOWN),
                      'ALGO-240': dict(received=KNOWN)})


def sample(request=KNOWN+1):
    book = dict(request=request, asof=request+1, received=request+2,
                asks=dict(levels=[[101+i, 1] for i in range(20)]),
                bids=dict(levels=[[100-i, 1] for i in range(20)]))
    return dict(schema=1, source='fixture-1', ms=T, trigger=T,
                start=request, obs={'WLD:book': book})


class Synchronization(unittest.TestCase):
    def check_blocked(self, first):
        later = sample(KNOWN+20)
        for rows in ([first, later], [later, first]):
            with self.subTest(rows=rows):
                result = first_book(model(), rows, 'WLD')
                self.assertEqual(result['status'], 'invalid_book')
                self.assertIsNone(result['fill'])
                self.assertIsNone(result['asof'])

    def test_first_request_not_input_order(self):
        first, later = sample(), sample(KNOWN+20)
        before = deepcopy([model(), first, later])
        for rows in ([first, later], [later, first]):
            result = first_book(model(), rows, 'WLD')
            self.assertEqual(result, dict(status='synchronized', request=KNOWN+1,
                                         asof=KNOWN+2, received=KNOWN+3, fill=None))
        self.assertEqual([model(), first, later], before)

    def test_source_required_and_equal(self):
        for value in (None, '', ' ', 'another-run', 1):
            with self.subTest(source=value):
                first = sample()
                first['source'] = value
                self.check_blocked(first)
        first = sample()
        del first['source']
        self.check_blocked(first)

    def test_trigger_and_capture_minute_required(self):
        for key in ('trigger', 'ms'):
            for value in (T-MIN, T+MIN, T+1, str(T), True, None):
                with self.subTest(key=key, value=value):
                    first = sample()
                    first[key] = value
                    self.check_blocked(first)
            first = sample()
            del first[key]
            self.check_blocked(first)

    def test_exchange_clock_must_follow_signal_receipt(self):
        for asof in (T-1, KNOWN-1, KNOWN, KNOWN+4, '120012', True, None):
            with self.subTest(asof=asof):
                first = sample()
                first['obs']['WLD:book']['asof'] = asof
                self.check_blocked(first)
        first = sample()
        del first['obs']['WLD:book']['asof']
        self.check_blocked(first)

    def test_clock_order_and_strict_deadline(self):
        for key, value in (('start', T-1), ('start', KNOWN+2),
                           ('received', KNOWN), ('received', T+MIN),
                           ('received', '120013'), ('received', True)):
            with self.subTest(key=key, value=value):
                first = sample()
                target = first if key == 'start' else first['obs']['WLD:book']
                target[key] = value
                self.check_blocked(first)
        last = sample(T+MIN-1)
        last['obs']['WLD:book'].update(asof=T+MIN-1, received=T+MIN-1)
        self.assertEqual(first_book(model(), [last], 'WLD')['status'], 'synchronized')
        for request in (KNOWN-1, KNOWN, T+MIN, T+MIN+1):
            with self.subTest(request=request):
                self.assertEqual(first_book(model(), [sample(request)], 'WLD')['status'],
                                 'no_book')

    def test_conflicts_and_identical_duplicates(self):
        first = sample()
        self.assertEqual(first_book(model(), [first, deepcopy(first)], 'WLD')['status'],
                         'synchronized')
        for key, value in (('source', 'another-run'), ('trigger', T-MIN),
                           ('start', KNOWN), ('schema', 2)):
            with self.subTest(key=key):
                conflicting = deepcopy(first)
                conflicting[key] = value
                for rows in ([first, conflicting], [conflicting, first]):
                    self.assertEqual(first_book(model(), rows, 'WLD')['status'],
                                     'invalid_book')
        conflicting = deepcopy(first)
        conflicting['obs']['WLD:book']['bids']['levels'][0][0] = 99
        self.assertEqual(first_book(model(), [first, conflicting], 'WLD')['status'],
                         'invalid_book')
        later = sample(KNOWN+20)
        conflicting = deepcopy(later)
        conflicting['source'] = 'another-run'
        self.assertEqual(first_book(model(), [later, conflicting, first], 'WLD')['status'],
                         'synchronized')

    def test_invalid_first_probe_never_replaced(self):
        for mutation in ('gap', 'schema', 'crossed', 'depth', 'size', 'request'):
            with self.subTest(mutation=mutation):
                first = sample()
                book = first['obs']['WLD:book']
                if mutation == 'gap':
                    book['gap'] = 'offline failure'
                elif mutation == 'schema':
                    first['schema'] = True
                elif mutation == 'crossed':
                    book['asks']['levels'][0][0] = 100
                elif mutation == 'depth':
                    book['asks']['levels'].pop()
                elif mutation == 'size':
                    book['bids']['levels'][0][1] = 'NaN'
                else:
                    book['request'] = None
                self.check_blocked(first)

    def test_missing_book_and_asset_binding(self):
        self.assertEqual(first_book(model(), [], 'WLD')['status'], 'no_book')
        first = sample()
        self.assertEqual(first_book(model(), [first], 'ALGO-120')['status'], 'no_book')
        first['obs'] = {'ALGO:book': first['obs']['WLD:book']}
        for arm in ('ALGO-120', 'ALGO-240'):
            self.assertEqual(first_book(model(), [first], arm)['status'], 'synchronized')

    def test_invalid_triggering_model(self):
        for key, value in (('source', None), ('source', ''), ('ms', T+1),
                           ('ms', -MIN), ('start', KNOWN+1)):
            with self.subTest(key=key, value=value):
                invalid = model()
                invalid[key] = value
                self.assertEqual(first_book(invalid, [sample()], 'WLD')['status'],
                                 'invalid_model')
        for value in (T-1, T+MIN, True, None):
            invalid = model()
            invalid['arms']['WLD']['received'] = value
            self.assertEqual(first_book(invalid, [sample()], 'WLD')['status'],
                             'invalid_model')
        invalid = model()
        invalid['arms']['WLD']['gap'] = 'missing model'
        self.assertEqual(first_book(invalid, [sample()], 'WLD')['status'], 'invalid_model')
        self.assertEqual(first_book(model(), [sample()], 'unknown')['status'], 'invalid_model')


if __name__ == '__main__':
    unittest.main()
