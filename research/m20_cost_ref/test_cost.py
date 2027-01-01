import math
import unittest

from research.m20_cost_ref.cost import net


class CostTests(unittest.TestCase):
    def test_cost_and_signed_funding(self):
        self.assertAlmostEqual(net(100, 1000, 5, 7), 104.3)
        self.assertAlmostEqual(net(100, 1000, -5, 14), 93.6)
        self.assertAlmostEqual(net(-10, 1000, -2, 7), -12.7)
        self.assertEqual(net(0, 1_000_000, 0, 10), -1000)

    def test_zero_turnover_or_bps(self):
        self.assertEqual(net(10, 0, -2, 14), 8)
        self.assertEqual(net(10, 1000, 2, 0), 12)
        self.assertEqual(net(0, 0, 0, 0), 0)

    def test_each_input_must_be_finite(self):
        for index in range(4):
            for value in (math.nan, math.inf, -math.inf):
                with self.subTest(index=index, value=value):
                    args = [1, 1, 1, 1]
                    args[index] = value
                    with self.assertRaises(ValueError):
                        net(*args)

    def test_turnover_and_bps_must_be_nonnegative(self):
        for args in ((1, -1, 1, 1), (1, 1, 1, -1)):
            with self.subTest(args=args):
                with self.assertRaises(ValueError):
                    net(*args)


if __name__ == "__main__":
    unittest.main()
