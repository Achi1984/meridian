import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from reference import split  # noqa: E402


class SplitTest(unittest.TestCase):
    def test_example(self):
        r = split(1000, 0.001, 0.9, 0.8, 0.01, 0.03)
        self.assertAlmostEqual(r[0], -50.0)
        self.assertAlmostEqual(r[1], -0.05)
        self.assertAlmostEqual(r[2], -10.0)
        self.assertAlmostEqual(r[3], -60.05)

    def test_matches_direct_pnl(self):
        size, fee, p, f, cp, cf = 2500, 0.0005, 0.85, 1.1, 0.02, 0.05
        a_direct = (size * 0.5 * (1 - p) + size * 0.5 * (1 - f)
                    - fee * size * 0.5 * (1 + p) - fee * size * 0.5 * (1 + f)
                    + size * cp + size * 0.5 * (cf - cp))
        b_direct = (size * (1 - f) - fee * size * (1 + f) + size * cf)
        self.assertAlmostEqual(split(size, fee, p, f, cp, cf)[3], a_direct - b_direct)

    def test_no_change(self):
        self.assertEqual(split(100, 0.001, 1.0, 1.0, 0.02, 0.02)[3], 0.0)

    def test_sum(self):
        r = split(10, 0.01, 0.7, 0.9, 0.0, 0.1)
        self.assertAlmostEqual(r[3], r[0] + r[1] + r[2])


if __name__ == "__main__":
    unittest.main()
