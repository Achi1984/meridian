import unittest

import numpy as np
import pandas as pd

from bootstrap import compare, _weekly


def ledger(values):
    days = pd.date_range('2021-12-06', periods=len(values), freq='W-MON')
    return pd.DataFrame({'day': days.strftime('%Y-%m-%d'), 'net': values})


class ComparisonTests(unittest.TestCase):
    def test_calendar(self):
        frame = pd.DataFrame({'day': ['2021-12-01', '2021-12-05', '2021-12-06', '2026-11-30'],
                              'net': [10, -6, -1, 8]})
        w = _weekly(frame)
        self.assertEqual(len(w), 262)
        np.testing.assert_equal(w[[0, 1, -1]], [4, -1, 8])
        self.assertEqual(np.count_nonzero(w), 3)

    def test_sign_and_top_five(self):
        a = ledger([1] * 10 + [-1])
        b = ledger([3] * 5 + [-3])
        result = compare(a, b)
        self.assertAlmostEqual(result['delta'], 3 / 262)
        self.assertAlmostEqual(result['share_delta'], 50.)
        self.assertEqual(result, compare(a, b))
        reverse = compare(b, a)
        self.assertAlmostEqual(reverse['low'], -result['high'])
        self.assertAlmostEqual(reverse['share_high'], -result['share_low'])

    def test_paired(self):
        x = ledger([1, -3, 10] * 50)
        result = compare(x, x)
        self.assertEqual(result['valid'], 5000)
        for key in ('delta', 'low', 'high', 'share_delta', 'share_low', 'share_high'):
            self.assertEqual(result[key], 0.)

    def test_sparse(self):
        x = ledger([1])
        r = compare(x, x)
        self.assertTrue(0 < r['valid'] < 5000)
        self.assertEqual(r['share_low'], 0.)

    def test_no_profits(self):
        r = compare(pd.DataFrame(), ledger([-4]))
        self.assertEqual(r['valid'], 0)
        self.assertTrue(np.isnan([r['share_delta'], r['share_low'], r['share_high']]).all())
        self.assertTrue(np.isfinite([r['low'], r['high']]).all())

    def test_invalid(self):
        for day, net in [('2021-11-30', 1), ('2026-12-01', 1), ('2022-05-01', np.inf)]:
            with self.assertRaises(ValueError):
                compare(pd.DataFrame({'day': [day], 'net': [net]}), pd.DataFrame())
