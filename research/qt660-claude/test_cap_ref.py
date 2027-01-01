import math
import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from cap_ref import cap


class CapTest(unittest.TestCase):
    def test_werte(self):
        self.assertAlmostEqual(cap(0, 0, 1), 0.5)
        self.assertAlmostEqual(cap(1, 0, 1), 0.5)
        self.assertAlmostEqual(cap(1, 0.5, 2), 0.0)
        self.assertAlmostEqual(cap(0.5, 0.1, 2), (1 / 1.5 - 0.1) / 2)
        self.assertAlmostEqual(cap(-1, 0.2, 1), 0.5)
        self.assertAlmostEqual(cap(0, 0.2, 2), 0.4)
        self.assertAlmostEqual(cap(0, 0.5, 2), 0.25)

    def test_negative_rho_wie_null(self):
        self.assertEqual(cap(-0.7, 0.1, 2), cap(0, 0.1, 2))

    def test_ungueltig(self):
        for args in [(1.1, 0, 1), (-1.1, 0, 1), (0, -0.1, 1), (0, 0.51, 1),
                     (0, 0, 0), (0, 0, 3), (0, 0, 1.0), (0, 0, True),
                     (True, 0, 1), (math.nan, 0, 1), (0, math.nan, 1),
                     (math.inf, 0, 1), ("0", 0, 1), (0, None, 1)]:
            with self.assertRaises(ValueError, msg=args):
                cap(*args)


if __name__ == "__main__":
    unittest.main()
