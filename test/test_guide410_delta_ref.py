import math
import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "research", "guide410-claude"))
from delta_ref import delta  # noqa: E402


class DeltaRef(unittest.TestCase):
    def test_long_price_only(self):
        # qty 10, Exit 110 -> 105: -50
        self.assertAlmostEqual(delta("long", 100, 110, 105, 0, 0, 1000, 0), -50.0)

    def test_short_sign(self):
        self.assertAlmostEqual(delta("short", 100, 90, 95, 0, 0, 1000, 0), -50.0)
        self.assertAlmostEqual(delta("short", 100, 110, 105, 0, 0, 1000, 0), 50.0)

    def test_bp_only_exit_differs(self):
        # 10 bp auf Exit: qty 10, (105-110)*10*0.001 = -0.05
        self.assertAlmostEqual(delta("long", 100, 110, 105, 0, 0, 1000, 10), -50.0 + 0.05)

    def test_funding_carry_pairs(self):
        d = delta("long", 100, 100, 100, (1.0, 0.4), (0.5, 0.0), 1000, 0)
        self.assertAlmostEqual(d, (0.4 - 1.5) * 10)

    def test_scalar_payment_cancels(self):
        self.assertAlmostEqual(delta("long", 100, 100, 100, 2, 3, 1000, 5), 0.0)

    def test_zero_when_early_equals_exit(self):
        self.assertTrue(math.isclose(delta("short", 50, 40, 40, (1, 1), (1, 1), 500, 7), 0.0, abs_tol=1e-12))

    def test_invalid(self):
        with self.assertRaises(ValueError):
            delta("flat", 100, 100, 100, 0, 0, 1, 0)
        with self.assertRaises(ValueError):
            delta("long", 0, 100, 100, 0, 0, 1, 0)


if __name__ == "__main__":
    unittest.main()
