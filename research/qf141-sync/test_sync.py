"""Offline checks for QF141's source-bound, first-capture policy."""
import unittest

from sync141 import probe

SOURCE = '123-1'
SLOT = 1_800_000
KNOWN = SLOT + 8_100


def sample(start=KNOWN + 500, bid=100):
    book = dict(request=start + 1, asof=start + 2, received=start + 3,
                bids={'levels': [[str(bid-i), '1'] for i in range(20)]},
                asks={'levels': [[str(bid+1+i), '1'] for i in range(20)]})
    return dict(schema=1, ms=SLOT, trigger=SLOT, source=SOURCE, start=start,
                obs={'WLD:book': book, 'ALGO:book': book})


def quote(rows, side=1, contracts=2, arm='WLD'):
    return probe(rows, SOURCE, SLOT, KNOWN, arm, side, contracts)


class SyncTests(unittest.TestCase):
    def test_exact_source_trigger_and_minute(self):
        for field, value in [('source', '124-1'), ('trigger', SLOT-60000), ('ms', SLOT+60000)]:
            with self.subTest(field=field):
                other = sample()
                other[field] = value
                self.assertNotEqual(quote([other])['status'], 'quoted')
        unrelated = dict(sample(bid=75), source='124-1')
        self.assertEqual(quote([unrelated, sample(KNOWN+700)])['vwap'], 99.5)

    def test_first_start_wins_independent_of_order(self):
        first, later = sample(), sample(KNOWN+600, 150)
        for rows in ([first, later], [later, first]):
            self.assertEqual(quote(rows)['vwap'], 99.5)

    def test_conflicting_first_capture_blocks_pair(self):
        self.assertNotEqual(quote([sample(), sample(bid=130)])['status'], 'quoted')

    def test_no_fallback_after_incomplete_first_capture(self):
        for field in ('asks', 'bids'):
            bad = sample()
            bad['obs']['WLD:book'][field]['levels'].pop()
            self.assertNotEqual(quote([sample(KNOWN+900), bad])['status'], 'quoted')

    def test_signal_and_exchange_clock_boundaries(self):
        for start, updates in [(KNOWN-1, {}), (KNOWN+500, {'asof': KNOWN}),
                               (KNOWN+500, {'asof': KNOWN+504}),
                               (KNOWN+500, {'received': SLOT+60000})]:
            with self.subTest(start=start, updates=updates):
                bad = sample(start)
                bad['obs']['WLD:book'].update(updates)
                self.assertNotEqual(quote([bad, sample(KNOWN+900)])['status'], 'quoted')
        self.assertEqual(quote([sample(SLOT+59996)])['status'], 'quoted')

    def test_full_size_with_costs(self):
        for arm, side, gross, rate in [('WLD', 1, 199, .0008), ('WLD', -1, 203, .0008),
                                       ('ALGO-120', 1, 1990, .0007),
                                       ('ALGO-240', 1, 1990, .0007)]:
            with self.subTest(arm=arm, side=side):
                q = quote([sample()], side, arm=arm)
                self.assertEqual(q['status'], 'quoted')
                self.assertAlmostEqual(q['fee'], gross*rate)
                self.assertAlmostEqual(q['net'], side*gross-gross*rate)

    def test_depth_boundary(self):
        self.assertEqual(quote([sample()], contracts=20)['status'], 'quoted')
        self.assertNotEqual(quote([sample()], contracts=21)['status'], 'quoted')
