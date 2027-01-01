import math
import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from pressure_ref import flags  # noqa: E402


class PressureRef(unittest.TestCase):
    def test_oi(self):
        self.assertEqual(flags(1, 1, 1, 1, 1, 10, 9)[0], True)
        self.assertEqual(flags(1, 1, 1, 1, 1, 10, 10)[0], False)
        self.assertEqual(flags(1, 1, 1, 1, 1, 9, 10)[0], False)
        for a, b in [(None, 1), (1, None), (0, 0), (5, 0), (5, -1), (-1, -2),
                     (math.nan, 1), (2, math.nan), (math.inf, 1), ("3", "2")]:
            self.assertFalse(flags(1, 1, 1, 1, 1, a, b)[0], (a, b))

    def test_faded_buy(self):
        self.assertTrue(flags(1, 10, 8, 10, 6, None, None)[1])
        self.assertFalse(flags(1, 10, 6, 10, 8, None, None)[1])
        self.assertFalse(flags(1, 10, 8, 10, 8, None, None)[1])

    def test_faded_sell(self):
        self.assertTrue(flags(-1, 10, 2, 10, 4, None, None)[1])
        self.assertFalse(flags(-1, 10, 4, 10, 2, None, None)[1])

    def test_sign_change_and_zero(self):
        self.assertTrue(flags(1, 10, 8, 10, 2, None, None)[1])
        self.assertFalse(flags(1, 10, 5, 10, 2, None, None)[1])  # Druck 0 nicht positiv
        self.assertFalse(flags(1, 10, 2, 10, 1, None, None)[1])  # negativ
        self.assertTrue(flags(-1, 10, 2, 10, 8, None, None)[1])

    def test_exact_boundaries(self):
        # 0.1+0.2 vs 0.3 dürfen nicht durch Rundung kippen
        self.assertFalse(flags(1, 1.0, 0.1 + 0.2, 1.0, 0.1 + 0.2, None, None)[1])
        self.assertTrue(flags(1, 3, 2, 3, 1.9999999999999998, None, None)[1])
        self.assertFalse(flags(1, 3, 2, 3, 2, None, None)[1])
        self.assertTrue(flags(1, 1e-300, 0.6e-300, 1e-300, 0.5e-300, None, None)[1])

    def test_invalid_only_faded_false(self):
        bad = [None, 0, -1, math.nan, math.inf, "x", True]
        for v in bad:
            self.assertEqual(flags(1, v, 1, 10, 6, 10, 9), (True, False), v)
            self.assertEqual(flags(1, 10, 8, v, 1, 10, 9), (True, False), v)
        for b in [None, -1, 11, math.nan, math.inf, "x"]:
            self.assertEqual(flags(1, 10, b, 10, 6, 10, 9), (True, False), b)
            self.assertEqual(flags(1, 10, 8, 10, b, 10, 9), (True, False), b)

    def test_independent(self):
        self.assertEqual(flags(1, 10, 8, 10, 6, None, 5), (False, True))
        self.assertEqual(flags(1, 10, 8, 10, 6, 5, 6), (False, True))
        self.assertEqual(flags(1, 10, 8, 10, 6, 10, 9), (True, True))

    def test_bad_direction(self):
        self.assertEqual(flags(0, 10, 8, 10, 6, 10, 9), (True, False))
        self.assertEqual(flags(None, 10, 8, 10, 6, 10, 9), (True, False))


if __name__ == "__main__":
    unittest.main()
