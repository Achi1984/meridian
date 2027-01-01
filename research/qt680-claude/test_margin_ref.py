import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from margin_ref import breach  # noqa: E402


class BreachTest(unittest.TestCase):
    def test_no_move_no_breach(self):
        self.assertFalse(breach(1, 100, 100, 10, 0))

    def test_long_drop(self):
        self.assertTrue(breach(1, 100, 90, 10, 0))
        self.assertFalse(breach(1, 100, 95, 10, 0))

    def test_short_rise(self):
        self.assertTrue(breach(-1, 100, 110, 10, 0))
        self.assertFalse(breach(-1, 100, 105, 10, 0))

    def test_cost_raises_risk(self):
        self.assertFalse(breach(1, 100, 95, 10, 0.01))
        self.assertTrue(breach(1, 100, 95, 10, 0.06))

    def test_equality_counts(self):
        # 1/2 + (-0.5) - 0 = 0 <= 0.005*0.5
        self.assertTrue(breach(1, 100, 50, 2, 0))
        self.assertTrue(breach(1, 100, 100, 4, 0.25))
        self.assertFalse(breach(1, 100, 100, 4, 0.24))

    def test_invalid(self):
        with self.assertRaises(ValueError):
            breach(0, 100, 100, 10, 0)
        with self.assertRaises(ValueError):
            breach(1, 0, 100, 10, 0)


if __name__ == "__main__":
    unittest.main()
