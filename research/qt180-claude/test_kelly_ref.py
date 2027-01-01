import math
import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(__file__))
from kelly_ref import size, wealth


class SizeTest(unittest.TestCase):
    def test_few_observations(self):
        self.assertEqual(size([0.1] * 29), 0.0)
        self.assertEqual(size([]), 0.0)

    def test_nonpositive_mean(self):
        self.assertEqual(size([0.1, -0.1] * 20), 0.0)
        self.assertEqual(size([-0.05] * 40), 0.0)

    def test_always_win_caps_at_one(self):
        self.assertAlmostEqual(size([0.02] * 30), 0.25 * 30 / 60)

    def test_interior_optimum(self):
        rs = [0.5, -0.4] * 20
        n = len(rs)
        f = size(rs) / (0.25 * n / (n + 30))
        self.assertTrue(0 < f < 1)
        ll = lambda x: sum(math.log(1 + x * r) for r in rs)
        self.assertGreaterEqual(ll(f), ll(f + 1e-4))
        self.assertGreaterEqual(ll(f), ll(f - 1e-4))
        # analytisch: p=.5, Gewinn .5, Verlust .4 -> f=(.5*.5-.5*.4)/(.5*.4)... numerisch 0.25
        self.assertAlmostEqual(f, 0.25, places=6)

    def test_invalid(self):
        for bad in ([-1.0], [float("nan")], [float("inf")]):
            with self.assertRaises(ValueError):
                size(bad + [0.1] * 40)


class WealthTest(unittest.TestCase):
    def test_basic(self):
        self.assertAlmostEqual(wealth([0.1, -0.5], [1, 0.5]), 1000 + 100 - 0.5 * 1000 * 0.5)

    def test_cap(self):
        self.assertAlmostEqual(wealth([1.0, 1.0], [1, 1]), 2000 + 1000)

    def test_capital_below_cap(self):
        self.assertAlmostEqual(wealth([-0.5, 0.5], [1, 1]), 500 + 250)

    def test_empty_and_length(self):
        self.assertEqual(wealth([], []), 1000.0)
        with self.assertRaises(ValueError):
            wealth([0.1], [])


if __name__ == "__main__":
    unittest.main()
