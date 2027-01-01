import unittest
from decimal import Decimal
from fractions import Fraction
from itertools import product

from decompose import FIELDS, decompose


def reference(e, l):
    """Independent piecewise reference: follow the result path through the sign regions."""
    e, l = Fraction(e), Fraction(l)
    out = dict(missed_profit=0, gain_reduction=0, avoided_loss=0, loss_reduction=0)
    if e >= 0 and l >= 0:            # profit only
        out['missed_profit' if l > e else 'gain_reduction'] = abs(l - e)
    elif e <= 0 and l <= 0:          # loss only
        out['avoided_loss' if l < e else 'loss_reduction'] = abs(l - e)
    elif e > 0 > l:                  # profit early, loss late
        out['gain_reduction'] = e
        out['avoided_loss'] = -l
    else:                            # loss early, profit late
        out['loss_reduction'] = -e
        out['missed_profit'] = l
    return {k: Fraction(v) for k, v in out.items()}


class Decompose(unittest.TestCase):
    def test_against_reference_grid(self):
        vals = [Fraction(n, 4) for n in range(-24, 25, 3)] + [0]
        for e, l in product(vals, vals):
            r, got = reference(e, l), decompose(e, l)
            for k in r:
                self.assertEqual(got[k], r[k], (k, e, l))
            self.assertEqual(got['early_minus_late'], e - l)
            self.assertEqual(got['late_minus_early'], l - e)

    def test_identity(self):
        vals = [-7.5, -1, -0.25, 0, 0.25, 3, 10]
        for e, l in product(vals, vals):
            d = decompose(e, l)
            self.assertAlmostEqual(
                d['early_minus_late'],
                d['gain_reduction'] - d['missed_profit'] + d['avoided_loss'] - d['loss_reduction'])
            self.assertAlmostEqual(d['early_minus_late'], -d['late_minus_early'])

    def test_fixed_cases(self):
        d = decompose(5, 10)
        self.assertEqual((d['missed_profit'], d['avoided_loss']), (5, 0))
        d = decompose(-5, -12)
        self.assertEqual((d['missed_profit'], d['avoided_loss']), (0, 7))
        d = decompose(-5, 10)          # recovery: only the part above zero is missed profit
        self.assertEqual((d['missed_profit'], d['avoided_loss'], d['loss_reduction']), (10, 0, 5))
        d = decompose(8, -3)           # sign change, profit to loss
        self.assertEqual((d['missed_profit'], d['avoided_loss'], d['gain_reduction']), (0, 3, 8))

    def test_opposite_directions(self):
        d = decompose(10, 4)
        self.assertEqual((d['missed_profit'], d['gain_reduction']), (0, 6))
        d = decompose(-12, -5)
        self.assertEqual((d['avoided_loss'], d['loss_reduction']), (0, 7))

    def test_zero(self):
        d = decompose(0, 0)
        self.assertTrue(all(d[k] == 0 for k in FIELDS))
        d = decompose(0, 3)
        self.assertEqual((d['missed_profit'], d['avoided_loss']), (3, 0))
        d = decompose(0, -3)
        self.assertEqual((d['missed_profit'], d['avoided_loss']), (0, 3))
        d = decompose(3, 0)
        self.assertEqual((d['missed_profit'], d['avoided_loss'], d['gain_reduction']), (0, 0, 3))

    def test_missing_values(self):
        for e, l in [(None, 1), (1, None), (None, None), (float('nan'), 1),
                     (1, float('inf')), ('x', 1), (Decimal('NaN'), 1), (True, 1)]:
            d = decompose(e, l)
            self.assertEqual(set(d), set(FIELDS))
            self.assertTrue(all(v is None for v in d.values()), (e, l))

    def test_decimal_and_mixed(self):
        d = decompose(Decimal('-0.10'), Decimal('0.25'))
        self.assertEqual(d['missed_profit'], Decimal('0.25'))
        self.assertEqual(d['loss_reduction'], Decimal('0.10'))
        d = decompose(Decimal('1.5'), 2)
        self.assertEqual(d['missed_profit'], Decimal('0.5'))


if __name__ == '__main__':
    unittest.main()
