import math
import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from kelly_ref import fraction  # noqa: E402


class KellyRefTest(unittest.TestCase):
    def test_all_zero(self):
        self.assertEqual(fraction([0, 0.0, 0]), 0.0)

    def test_coin_flip_closed_form(self):
        # +1 / -0.5 mit je 50 %: f* = 0.5 (p/a - q/b = 0.5/0.5 - 0.5/1)
        self.assertAlmostEqual(fraction([1.0, -0.5]), 0.5, places=12)

    def test_symmetric_win_loss(self):
        # +0.1 / -0.1: G' bei 0 ist 0 -> f = 0
        self.assertEqual(fraction([0.1, -0.1]), 0.0)

    def test_negative_edge(self):
        self.assertEqual(fraction([0.1, -0.2]), 0.0)

    def test_all_positive_caps_at_one(self):
        self.assertEqual(fraction([0.01, 0.02]), 1.0)

    def test_all_negative(self):
        self.assertEqual(fraction([-0.01, -0.5]), 0.0)

    def test_is_maximum_of_log_growth(self):
        rs = [0.3, -0.2, 0.1, -0.1, 0.25, -0.3]
        f = fraction(rs)
        self.assertTrue(0 < f < 1)
        g = lambda x: sum(math.log(1 + x * r) for r in rs)
        for d in (-0.01, 0.01):
            self.assertGreater(g(f), g(f + d))

    def test_invalid(self):
        for bad in ([], None, "abc", [float("nan")], [float("inf")], [-1],
                    [-1.5], [0.1, "x"], [True], [None], 5):
            with self.assertRaises(ValueError, msg=repr(bad)):
                fraction(bad)

    def test_accepts_tuple_and_ints(self):
        self.assertAlmostEqual(fraction((1, -0.5)), 0.5, places=12)


if __name__ == "__main__":
    unittest.main()
