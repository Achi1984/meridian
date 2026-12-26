import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from reference import holm, path  # noqa: E402


class PathTest(unittest.TestCase):
    def test_simple(self):
        prices = [1.0, 0.9, 0.95, 1.1, 1.0]
        funding = [0.0, 0.0, 0.0, 0.0, 0.01]
        r = path(prices, funding, 7201, 1000, 0.0)
        self.assertAlmostEqual(r[0], 0.1)
        self.assertAlmostEqual(r[1], 1 / 60)
        self.assertAlmostEqual(r[2], 2 / 60)  # 0.9 und 0.95 vor dem letzten
        self.assertAlmostEqual(r[3], 0.1)
        self.assertAlmostEqual(r[4], 0.2)  # 1.1 - 0.9
        self.assertAlmostEqual(r[6], 1000 * 0.01)
        self.assertAlmostEqual(r[5], 1000 * 0.1 - 1000 * 0.01)

    def test_fee_and_half_sale(self):
        prices = [1.0, 0.8, 1.0]
        funding = [0.0, 0.0, 0.0]
        r = path(prices, funding, 1, 100, 0.001)
        v1 = 100 * (1 - 0.8 - 0.001 * 1.8)
        v2 = 100 * (1 - 1.0 - 0.001 * 2.0)
        final = (v2 + v1) / 2
        self.assertAlmostEqual(r[6], final)
        self.assertAlmostEqual(r[5], max(0, v1) - final)

    def test_loss_only(self):
        r = path([1.0, 1.2], [0.0, 0.0], 7201, 10, 0.0)
        self.assertAlmostEqual(r[6], -2.0)
        self.assertAlmostEqual(r[5], 2.0)  # Maximum mindestens null
        self.assertEqual(r[2], 0.0)

    def test_first_minimum_and_errors(self):
        r = path([1.0, 0.9, 0.9, 1.0], [0] * 4, 7201, 1, 0)
        self.assertAlmostEqual(r[1], 1 / 60)
        with self.assertRaises(ValueError):
            path([1.0], [0.0, 0.0], 7201, 1, 0)


class HolmTest(unittest.TestCase):
    def test_holm(self):
        self.assertEqual(holm([0.01, 0.04, 0.03]), [0.03, 0.06, 0.06])
        self.assertEqual(holm([0.001, 0.9]), [0.002, 0.9])
        self.assertEqual(holm([]), [])

    def test_cap(self):
        self.assertEqual(holm([0.6, 0.7]), [1.0, 1.0])


if __name__ == "__main__":
    unittest.main()
