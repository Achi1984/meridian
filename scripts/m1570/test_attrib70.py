import unittest
import pandas as pd
from attrib70 import compare


def frame(*rows):
    return pd.DataFrame(rows, columns=['day', 'coin', 'net', 'reason']).assign(age=30, side=-1, hour=7)


class AttributionTest(unittest.TestCase):
    def test_components(self):
        a = frame(('2025-01-01','A',-25,'stop'),('2025-02-01','B',7,'expiry'),
                  ('2025-09-01','C',3,'expiry'))
        b = frame(('2025-01-01','A',5,'warning'),('2025-02-01','B',4,'warning'),
                  ('2025-10-01','D',-10,'stop'))
        _, e = compare(a,b)
        self.assertEqual(list(e.delta), [14,27,0,0])
        self.assertEqual(e.iloc[0].residual, -16)
        self.assertEqual(e.iloc[0].avoided_stop,1)
        self.assertEqual(e.iloc[0].clipped_delta,-3)

    def test_no_positive(self):
        a = frame(('2026-02-01','A',3,'expiry'))
        b = frame(('2026-02-01','A',1,'warning'))
        _, e = compare(a,b)
        self.assertEqual(e.iloc[-1].residual,-2)

    def test_invalid_change(self):
        with self.assertRaises(ValueError):
            compare(frame(('2026-02-01','A',3,'expiry')),frame(('2026-02-01','A',4,'expiry')))
