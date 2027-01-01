import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from res_ref import residual


class ResidualTest(unittest.TestCase):
    def test_exact_line(self):
        beta, r = residual([1, 2, 3], [3, 5, 7], 4, 9.5)
        self.assertAlmostEqual(beta, 2.0)
        self.assertAlmostEqual(r, 1.5)

    def test_intercept_ignored_in_slope(self):
        beta, _ = residual([0.01, 0.02, -0.01], [0.52, 0.54, 0.48], 0, 0)
        self.assertAlmostEqual(beta, 2.0)

    def test_two_points(self):
        self.assertEqual(residual([0, 1], [0, 3], 1, 3), (3.0, 0.0))

    def test_invalid(self):
        for args in (([1], [1], 0, 0), ([1, 2], [1], 0, 0), ([1, 1], [1, 2], 0, 0),
                     ([1, 2], [1, 2], float("nan"), 0), ([1, float("inf")], [1, 2], 0, 0),
                     ([1, 2], [1, "a"], 0, 0), ([1, 2], [1, 2], None, 0), (5, [1, 2], 0, 0)):
            with self.assertRaises(ValueError):
                residual(*args)


if __name__ == "__main__":
    unittest.main()
