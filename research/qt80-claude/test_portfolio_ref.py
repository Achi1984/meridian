import math
import os
import random
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from portfolio_ref import weights  # noqa: E402


def S(x, y, a, b):
    return sum(math.log(1 + x * u + y * v) for u, v in zip(a, b))


def grid_best(a, b, n=400):
    best = -1e18
    for i in range(n + 1):
        x = i / n
        for j in range(n + 1 - i):
            best = max(best, S(x, j / n, a, b))
    return best


class PortfolioRefTest(unittest.TestCase):
    def test_single_asset_kelly(self):
        # a: +0.5/-0.25 je 50 %, b: schlecht -> y=0; Kelly x = 1 (begrenzt)
        a, b = [0.5, -0.25], [-0.1, -0.1]
        x, y = weights(a, b)
        self.assertAlmostEqual(y, 0.0, places=6)
        self.assertAlmostEqual(x, 1.0, places=6)

    def test_interior_optimum(self):
        a = [0.4, 0.4, 0.4, -0.6]
        x, y = weights(a, [0.0] * 4)
        self.assertTrue(0 < x < 1 or x == 1.0)
        self.assertAlmostEqual(y, 0.0, places=6)
        self.assertGreaterEqual(S(x, y, a, [0.0] * 4) + 1e-12, S(min(1, x + 1e-3), 0, a, [0.0] * 4))
        self.assertGreaterEqual(S(x, y, a, [0.0] * 4) + 1e-12, S(max(0, x - 1e-3), 0, a, [0.0] * 4))

    def test_negative_expectation_gives_zero(self):
        a, b = [0.1, -0.2], [0.05, -0.15]
        self.assertEqual(weights(a, b), (0.0, 0.0))

    def test_constraints_and_grid(self):
        rng = random.Random(7)
        for _ in range(15):
            n = rng.randint(2, 8)
            a = [rng.uniform(-0.3, 0.4) for _ in range(n)]
            b = [rng.uniform(-0.3, 0.4) for _ in range(n)]
            x, y = weights(a, b)
            self.assertGreaterEqual(x, 0.0)
            self.assertGreaterEqual(y, 0.0)
            self.assertLessEqual(x + y, 1.0 + 1e-12)
            self.assertGreaterEqual(S(x, y, a, b) + 1e-8, grid_best(a, b, 120))
            self.assertGreaterEqual(S(x, y, a, b) + 1e-8, 0.0)

    def test_two_uncorrelated_assets_beat_one(self):
        a = [0.2, 0.2, -0.1, -0.1]
        b = [0.2, -0.1, 0.2, -0.1]
        x, y = weights(a, b)
        self.assertGreater(x, 0.1)
        self.assertGreater(y, 0.1)
        self.assertAlmostEqual(x, y, places=5)

    def test_identical_assets_sum_invariant(self):
        a = [0.3, -0.2, 0.1]
        x, y = weights(a, a)
        x1, _ = weights(a, [0.0] * 3)
        self.assertAlmostEqual(x + y, x1, places=5)

    def test_invalid_input(self):
        for a, b in (([], []), ([0.1], [0.1, 0.2]), ([-1.0], [0.0]),
                     ([float("nan")], [0.0]), ([0.0], [float("inf")])):
            with self.assertRaises(ValueError):
                weights(a, b)


if __name__ == "__main__":
    unittest.main()
