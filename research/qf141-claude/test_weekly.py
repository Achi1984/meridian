import unittest
from fractions import Fraction
from decimal import Decimal
from weekly import stability

W = ['2026-12-07', '2026-12-14', '2026-12-21', '2026-12-28']


def ref(values):
    """Unabhängige Referenz mit Fraction, ohne Code aus weekly.py."""
    vals = [Fraction(v) for v in values]
    tot = sum(vals)
    sg = lambda x: (x > 0) - (x < 0)
    loo = [tot - v for v in vals]
    ab = sum(abs(v) for v in vals)
    return tot, loo, [sg(x) == sg(tot) for x in loo], (max(abs(v) for v in vals) / ab if ab else None)


class Weekly(unittest.TestCase):
    def check(self, values):
        r = stability(dict(zip(W, values)))
        tot, loo, same, conc = ref(values)
        self.assertEqual(Fraction(r['total']), tot)
        self.assertEqual([Fraction(r['leave_one_out'][k]['total']) for k in W], loo)
        self.assertEqual([r['leave_one_out'][k]['same_sign'] for k in W], same)
        self.assertEqual(None if conc is None else Fraction(r['concentration']), conc)
        return r

    def test_matches_reference(self):
        for vals in ([10, 20, 30, 40], [100, -1, -2, -3], [5, -5, 3, -3], [0, 0, 0, 0], [-4, -6, 1, -9]):
            self.check(vals)

    def test_sign_flip_when_week_removed(self):
        r = self.check([100, -30, -30, -30])
        self.assertEqual(r['sign'], 1)
        self.assertFalse(r['leave_one_out'][W[0]]['same_sign'])
        self.assertFalse(r['all_same_sign'])

    def test_zero_counts_as_own_sign(self):
        r = self.check([5, -5, 3, -3])  # Summe 0
        self.assertEqual(r['sign'], 0)
        self.assertFalse(r['leave_one_out'][W[0]]['same_sign'])  # -> -5 gegen 0
        r = self.check([5, 5, -5, -5])
        self.assertEqual(r['leave_one_out'][W[2]]['sign'], 1)

    def test_concentration(self):
        self.assertEqual(self.check([50, -50, 0, 0])['concentration'], Fraction(1, 2))
        self.assertIsNone(self.check([0, 0, 0, 0])['concentration'])
        self.assertEqual(self.check([10, 10, 10, 10])['concentration'], Fraction(1, 4))

    def test_missing_values_block(self):
        for bad in (None, float('nan'), float('inf'), True, 1.5, 'x'):
            with self.assertRaises((ValueError, ArithmeticError)):
                stability(dict(zip(W, [1, 2, bad, 4])))
        with self.assertRaises(ValueError):  # Lücke in der Wochenfolge
            stability({W[0]: 1, W[1]: 2, W[3]: 4})
        with self.assertRaises(ValueError):  # kein Montag
            stability({'2026-12-08': 1, '2026-12-15': 2})

    def test_one_week_insufficient(self):
        self.assertEqual(stability({W[0]: 5})['status'], 'insufficient')
        self.assertEqual(stability({})['status'], 'insufficient')
        self.assertEqual(stability({W[0]: 5, W[1]: 6})['status'], 'ok')

    def test_decimal_strings_exact(self):
        r = stability({W[0]: '0.1', W[1]: '0.2', W[2]: '-0.3'})
        self.assertEqual(r['total'], 0)
        self.assertEqual(r['sign'], 0)


if __name__ == '__main__':
    unittest.main()
