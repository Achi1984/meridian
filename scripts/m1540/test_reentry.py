import unittest
from types import SimpleNamespace
import numpy as np
from reentry import start_hour, short_leg


class ReentryTests(unittest.TestCase):
    def setUp(self):
        self.bars = np.full((120, 4), 80.)
        self.f = np.zeros(121)
        self.row = (SimpleNamespace(entry=100., exit=80.), self.bars, self.f, None, None)

    def test_strict_next_open(self):
        self.bars[5, 0] = 79.
        self.bars[8, 0] = 78.
        self.assertEqual(start_hour(self.bars, 4), 9)

    def test_expiry_boundary(self):
        self.bars[119, 0] = 79.
        self.assertIsNone(start_hour(self.bars, 115))
        self.bars[118, 0] = 79.
        self.assertEqual(start_hour(self.bars, 115), 119)
        curve, m, why = short_leg(self.row, 119, 0, 0)
        self.assertEqual((len(curve), m['hour'], why), (2, 1, 'expiry'))
        with self.assertRaises(ValueError):
            short_leg(self.row, 120, 0, 0)

    def test_rebased_funding(self):
        self.f[20:] = .04
        self.f[120] += .008
        curve, m, why = short_leg(self.row, 20, 10, 0)
        self.assertEqual((len(curve), m['hour'], why), (101, 100, 'expiry'))
        self.assertAlmostEqual(m['credit'], 2.5)
        self.assertAlmostEqual(m['net'], 2.)
        self.assertAlmostEqual(curve[0], -.25)

    def test_gap_and_slip(self):
        self.bars[18, :] = 96.
        self.f[19:] = .08
        curve, m, why = short_leg(self.row, 15, 0, 50)
        self.assertEqual((len(curve), m['hour'], why), (5, 3, 'stop'))
        self.assertAlmostEqual(m['net'], 250 * (1 - 1.2 * 1.005))

    def test_net_stop(self):
        self.bars[11, 1] = 90.
        self.f[11:] = -.01
        _, m, why = short_leg(self.row, 10, 14, 0)
        self.assertEqual(why, 'stop')
        self.assertAlmostEqual(m['net'], -25.)
        self.assertAlmostEqual(m['price'] + m['credit'] - m['fees'], m['net'])
