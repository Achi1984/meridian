import unittest
import numpy as np
from exits25 import planned


class PlannedExitTest(unittest.TestCase):
    def setUp(self):
        self.x = np.full(120, 100.)

    def test_squeeze_exact_three_hours(self):
        self.x[1:4] = [106, 105, 105]
        self.assertEqual(planned(self.x, 100, 'squeeze'), 4)
        self.x[3] = 104.99999
        self.assertEqual(planned(self.x, 100, 'squeeze'), 120)

    def test_trail_from_best_in_entry_points(self):
        self.x[1:5] = [90, 80, 84.99, 85]
        self.assertEqual(planned(self.x, 100, 'trail'), 5)
        self.assertEqual(planned(self.x, 100, 'target'), 2)
        self.assertEqual(planned(self.x, 100, 'combo'), 5)

    def test_combo_squeeze_first(self):
        self.x[3:6] = [105, 89, 94]
        self.assertEqual(planned(self.x, 100, 'combo'), 4)
        self.assertEqual(planned(self.x, 100, 'trail'), 6)
        self.assertEqual(planned(self.x, 100, 'hold'), 120)

    def test_trail_must_arm(self):
        self.x[2] = 90.0001
        self.assertEqual(planned(self.x, 100, 'trail'), 120)

    def test_decimal_boundary(self):
        self.x[:] = .1
        self.x[4:6] = [.09, .095]
        self.assertEqual(planned(self.x, .1, 'trail'), 6)
        self.x[3] = .105
        self.assertEqual(planned(self.x, .1, 'squeeze'), 4)

    def test_expiry(self):
        self.x[-1] = 89
        self.assertEqual(planned(self.x, 100, 'target'), 120)
        self.x[-2] = 89
        self.assertEqual(planned(self.x, 100, 'target'), 119)

    def test_invalid_inputs(self):
        with self.assertRaises(ValueError):
            planned(self.x, 100, 'invalid')
        with self.assertRaises(ValueError):
            planned(self.x[:-1], 100, 'target')
