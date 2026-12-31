import unittest
from availability import ARMS, MIN, coverage


def model(i, offset=0):
    t = MIN*i
    return dict(ms=t, start=t+offset, source='fixture', kind='provisional_model',
                eligible_for_qf71=False, arms={a: dict(received=t+10, mark_ms=t) for a in ARMS})


def book(t):
    b = dict(request=t, asof=t+1, received=t+2,
             bids=dict(levels=[[100-i, 1] for i in range(20)]),
             asks=dict(levels=[[101+i, 1] for i in range(20)]))
    return dict(ms=t//MIN*MIN, start=t, schema=1, obs={'WLD:book': b})


class Coverage(unittest.TestCase):
    def test_overlap_and_edge_gaps(self):
        first = model(1)
        first['arms']['WLD'] = {'gap': 'no observation'}
        result = coverage([model(1, 1), model(3), first], [], 0, 6*MIN)
        w = result['WLD']
        self.assertEqual((w['expected'], w['observed'], w['missing'], w['explicit_gaps'],
                          w['longest_gap'], w['duplicates']), (6, 1, 4, 1, 3, 1))
        self.assertEqual(result['ALGO-120']['longest_gap'], 2)
        self.assertEqual(result['ALGO-240']['observed'], 2)

    def test_windows(self):
        rows = [model(0), model(1)]
        out = coverage(rows, [book(10), book(MIN+5), book(MIN+11)], 0, 2*MIN)
        self.assertEqual(out['WLD']['strict'], dict(eligible=2, two_sided=1, failures={'no_book': 1}))
        self.assertEqual(out['WLD']['diagnostic'], dict(eligible=1, two_sided=1, failures={}))
        self.assertEqual(out['ALGO-120']['strict']['two_sided'], 0)

    def test_invalid_first_book_not_replaced(self):
        bad = book(11)
        bad['obs']['WLD:book']['asks']['levels'][0][0] = 100
        out = coverage([model(0)], [book(20), bad], 0, 2*MIN)
        for mode in ('strict', 'diagnostic'):
            self.assertEqual(out['WLD'][mode]['failures'], {'invalid_book': 1})

    def test_empty_and_invalid(self):
        w = coverage([], [], 0, MIN)['WLD']
        self.assertEqual((w['longest_gap'], w['strict']['eligible']), (1, 0))
        with self.assertRaises(ValueError):
            coverage([model(0, 11)], [], 0, MIN)
        with self.assertRaises(ValueError):
            coverage([], [], 1, MIN)
