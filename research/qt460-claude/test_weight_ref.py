import math
import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from weight_ref import weight  # noqa: E402


def g(rs, f):
    return sum(math.log(1 + f * r) for r in rs)


class WeightTest(unittest.TestCase):
    def test_short_is_zero(self):
        self.assertEqual(weight([0.1] * 29), 0.0)
        self.assertEqual(weight([]), 0.0)

    def test_invalid(self):
        for bad in ([0.1, float("nan")], [float("inf")], [-1.0], [-2], [True], ["a"], None, 5):
            with self.assertRaises(ValueError):
                weight(bad)
        with self.assertRaises(ValueError):
            weight([0.1] * 5 + [-1.0])

    def test_nonpositive_mean_is_zero(self):
        self.assertEqual(weight([0.1, -0.1] * 20), 0.0)
        self.assertEqual(weight([0.0] * 40), 0.0)
        self.assertEqual(weight([-0.01] * 40), 0.0)

    def test_all_positive_caps_at_one(self):
        n = 40
        self.assertAlmostEqual(weight([0.05] * n), 0.25 * n / (n + 30))

    def test_interior_optimum(self):
        rs = [0.2, -0.1, -0.1, 0.05] * 10
        n = len(rs)
        w = weight(rs) * 4 * (n + 30) / n
        grid = max((i / 10000 for i in range(10001)), key=lambda f: g(rs, f))
        self.assertAlmostEqual(w, grid, delta=1e-4)
        self.assertTrue(0 < w < 1)

    def test_huge_values(self):
        rs = [1e308, -0.5] * 20
        self.assertGreaterEqual(weight(rs), 0.0)

    def test_tuple_and_ints(self):
        self.assertAlmostEqual(weight(tuple([1] * 30)), 0.25 * 0.5)


if __name__ == "__main__":
    unittest.main()
