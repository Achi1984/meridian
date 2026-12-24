import unittest
from types import SimpleNamespace
import numpy as np
from partial import partial, replay


class PartialTest(unittest.TestCase):
    def setUp(self):
        self.bars = np.full((120, 4), 100.)
        self.bars[1] = 90.
        self.bars[2] = 91.
        self.f = np.zeros(121)
        self.row = (SimpleNamespace(entry=100., exit=80.), self.bars, self.f, 0, 0)

    def test_partial_expiry(self):
        self.f[2:] = .001
        self.f[3:] = .004
        curve, m, event = partial(self.row, 'hold', 7, 0)
        self.assertEqual(event, 'partial+expiry')
        self.assertEqual(m['hour'], 120)
        self.assertAlmostEqual(m['price'], 125*(.09+.2))
        self.assertAlmostEqual(m['credit'], 125*(.001+.004))
        self.assertAlmostEqual(m['fees'], 125*.0007*(1.91+1.80))
        self.assertAlmostEqual(curve[3], 125*(.09+.001-.0007*1.91+.004-.0007))
        self.assertAlmostEqual(curve[-1], m['price'] + m['credit'] - m['fees'])
        self.assertEqual(curve[-1], m['net'])

    def test_target_then_intrabar_stop(self):
        self.bars[2,1] = 120.
        _, m, event = partial(self.row, 'hold', 7, 0)
        self.assertEqual(event, 'partial+stop')
        self.assertEqual(m['hour'], 2)
        self.assertAlmostEqual(m['net'], 125*(.09-.0007*1.91-.10))

    def test_gap(self):
        self.bars[2] = 120.
        curve, m, event = partial(self.row, 'hold', 7, 50)
        self.assertEqual(event, 'stop')
        self.assertLess(m['net'], -51.)
        np.testing.assert_array_equal(curve, replay(self.row,'hold',7,50)[0])

    def test_warning_first(self):
        self.bars[:3] = 100.
        self.bars[3] = 106.
        self.bars[6] = 89.
        _, m, event = partial(self.row, 'squeeze', 7, 0)
        self.assertEqual((event,m['hour']), ('squeeze',4))

    def test_custom_signal(self):
        def custom(row, kind, bp, slip):
            self.assertIn(kind, ('custom', 'target'))
            return replay(row, 'squeeze' if kind == 'custom' else kind, bp, slip)
        _, m, event = partial(self.row, 'custom', 7, 0, custom)
        self.assertEqual((event,m['hour']), ('partial+squeeze',5))
