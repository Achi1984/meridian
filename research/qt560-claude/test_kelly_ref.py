import math
import unittest

from kelly_ref import weight


def brute(xs):
    best, bf = None, 0.0
    for i in range(0, 100001):
        f = i / 100000
        v = math.fsum(math.log1p(f * x) for x in xs)
        if best is None or v > best + 1e-12:
            best, bf = v, f
    return bf


class T(unittest.TestCase):
    def test_short(self):
        self.assertEqual(weight([0.5] * 29), 0)
        self.assertEqual(weight([]), 0)

    def test_invalid(self):
        for bad in ([-1] * 30, [float("nan")] * 30, [float("inf")], [True], ["a"], [0.1, -1.5], None):
            with self.assertRaises(ValueError):
                weight(bad)

    def test_all_positive_cap(self):
        self.assertAlmostEqual(weight([0.1] * 30), 1 / 4 * 30 / 60)

    def test_negative_mean(self):
        self.assertEqual(weight([-0.1] * 30), 0)

    def test_zeros(self):
        self.assertEqual(weight([0.0] * 40), 0)

    def test_interior(self):
        xs = [0.5, -0.4] * 20
        f = weight(xs) * 4 * (len(xs) + 30) / len(xs)
        self.assertAlmostEqual(f, brute(xs), places=3)
        self.assertTrue(0 < f < 1)

    def test_interior_ref2(self):
        xs = [0.3] * 18 + [-0.5] * 12 + [0.1] * 5
        f = weight(xs) * 4 * (len(xs) + 30) / len(xs)
        self.assertAlmostEqual(f, brute(xs), places=3)


if __name__ == "__main__":
    unittest.main()
