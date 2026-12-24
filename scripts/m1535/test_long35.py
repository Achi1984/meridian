from types import SimpleNamespace
import unittest
import numpy as np
from long35 import long_leg


class LongTest(unittest.TestCase):
    def setUp(self):
        self.bars = np.full((120, 4), 100.)
        self.f = np.zeros(121)
        self.row = (SimpleNamespace(entry=80., exit=102.), self.bars, self.f, 0, 0)

    def test_expiry(self):
        self.bars[19, 0] = 110.
        self.bars[19, 2] = 50.
        curve, m, reason = long_leg(self.row, 7, 7, 50)
        self.assertEqual((len(curve), m['hour'], reason), (13, 12, 'expiry'))
        self.assertAlmostEqual(m['net'], 25 - 250*.0007*2.1)

    def test_end(self):
        self.assertAlmostEqual(long_leg(self.row, 108, 0, 0)[1]['price'], 5.)
        with self.assertRaises(ValueError):
            long_leg(self.row, 109, 0, 0)

    def test_funding_basis(self):
        self.f[7:] = .02
        self.f[19:] += .01
        self.f[20:] += .04
        curve, m, _ = long_leg(self.row, 7, 0, 0)
        self.assertAlmostEqual(curve[0], 0.)
        self.assertAlmostEqual(m['credit'], -2.)

    def test_stop(self):
        self.f[9:] = .01
        self.f[10:] += .05
        self.bars[9, 2] = 90.5
        curve, m, reason = long_leg(self.row, 7, 14, 0)
        self.assertEqual((len(curve), m['hour'], reason), (4, 2, 'stop'))
        self.assertAlmostEqual(m['net'], -25.)
        self.assertAlmostEqual(curve[-1], m['price'] + m['credit'] - m['fees'])

    def test_gap(self):
        self.bars[8] = 80.
        _, m, reason = long_leg(self.row, 7, 0, 50)
        self.assertEqual(reason, 'stop')
        self.assertAlmostEqual(m['net'], -51.)

    def test_credit_cannot_widen(self):
        self.f[8:] = -.01
        self.bars[8, 2] = 90.
        _, m, reason = long_leg(self.row, 7, 0, 0)
        self.assertEqual(reason, 'stop')
        self.assertAlmostEqual(m['net'], -23.)
