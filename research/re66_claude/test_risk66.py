import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from risk66 import weight


class WeightTest(unittest.TestCase):
    def test_half_vol(self):
        b = [0.02, -0.02] * 10
        s = [0.01, -0.01] * 10
        self.assertAlmostEqual(weight(s, b), 0.5)

    def test_capped_at_one(self):
        self.assertEqual(weight([0.04, -0.04] * 5, [0.01, -0.01] * 5), 1.0)

    def test_only_last_252(self):
        b = [0.02, -0.02] * 126
        s = [0.5, -0.5] * 10 + [0.01, -0.01] * 126
        self.assertAlmostEqual(weight(s, [0.9, -0.9] * 10 + b), 0.5)

    def test_zero_division(self):
        with self.assertRaises(ValueError):
            weight([0.01, -0.01], [0.0, 0.0])

    def test_invalid_input(self):
        with self.assertRaises(ValueError):
            weight([0.01], [0.01, 0.02])
        with self.assertRaises(ValueError):
            weight([0.01], [0.01])


if __name__ == "__main__":
    unittest.main()
