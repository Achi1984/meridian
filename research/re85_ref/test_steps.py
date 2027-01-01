import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from steps import levels


def series(n_flat=200, tail=()):
    return [100.0] * n_flat + list(tail)


class LevelsTest(unittest.TestCase):
    def test_flat_stays_full(self):
        self.assertEqual(levels(series(), [199], True), [1.0])

    def test_drop_reduces_immediately(self):
        c = series(tail=[50.0])
        self.assertEqual(levels(c, [199, 200], False), [1.0, 0.25])

    def test_gradual_recovery(self):
        c = [100.0] * 200 + [50.0] + [1000.0] * 3
        r = levels(c, [200, 201, 202, 203], True)
        self.assertEqual(r[0], 0.25)
        self.assertEqual(r[1], 0.5)
        self.assertEqual(r[2], 0.75)
        self.assertEqual(r[3], 1.0)

    def test_non_gradual_waits_for_position_12(self):
        c = [100.0] * 200 + [50.0] + [1000.0] * 30
        months = [200] + list(range(201, 213)) + [213]
        r = levels(c, months, False)
        self.assertEqual(r[0], 0.25)
        self.assertTrue(all(w == 0.25 for w in r[1:12]))
        self.assertEqual(r[12], 1.0)
