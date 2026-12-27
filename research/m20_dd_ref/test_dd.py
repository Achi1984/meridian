import math
import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from dd import drawdown  # noqa: E402


class DrawdownTest(unittest.TestCase):
    def test_basic(self):
        self.assertAlmostEqual(drawdown([100, 120, 90, 110, 60]), 0.5)

    def test_monotone_rising(self):
        self.assertEqual(drawdown([1, 2, 3]), 0.0)

    def test_single(self):
        self.assertEqual(drawdown([5]), 0.0)

    def test_open_valuation_at_end(self):
        self.assertAlmostEqual(drawdown([100, 110, 99]), 0.1)

    def test_invalid(self):
        for bad in ([], [0], [-1, 2], [1, float("nan")], [1, math.inf],
                    [1, None], [1, "2"], [True], "12", 5, None):
            with self.assertRaises(ValueError, msg=repr(bad)):
                drawdown(bad)


if __name__ == "__main__":
    unittest.main()
