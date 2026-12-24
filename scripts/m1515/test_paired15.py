import unittest
import pandas as pd
from paired15 import _weekly, paired


def frame(*rows):
    return pd.DataFrame(rows, columns=['day', 'net'])


class TestPaired(unittest.TestCase):
    def test_calendar(self):
        w = _weekly(frame(('2021-12-01', 1), ('2021-12-05', 3),
                          ('2021-12-06', 2), ('2026-11-30', -5)))
        self.assertEqual(len(w), 262)
        self.assertEqual((w[0], w[1], w[-1]), (4, 2, -5))
        self.assertFalse(w[2:-1].any())

    def test_joint_blocks(self):
        base = frame(('2024-01-03', 49), ('2024-01-03', 1), ('2025-11-01', -22))
        same = frame(('2024-01-01', 50), ('2025-11-02', -22))
        self.assertEqual(paired(base, same), dict(weeks=262, delta=0, low=0, high=0))

    def test_direction_and_seed(self):
        x = frame(('2022-01-01', 262))
        diff = paired(frame(), x)
        self.assertEqual(diff, paired(frame(), x))
        self.assertEqual(diff['delta'], 1)
        self.assertEqual(diff['low'], 0)
        self.assertGreater(diff['high'], 1)
        self.assertEqual(paired(x, frame())['low'], -diff['high'])

    def test_scope_and_missing(self):
        for day, net in [('2021-11-30', 5), ('2026-12-01', 5),
                         (None, 5), ('2025-01-01', float('nan'))]:
            with self.assertRaises(ValueError):
                paired(frame((day, net)), frame())
