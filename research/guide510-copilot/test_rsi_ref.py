import unittest

from rsi_ref import rsi


class RsiTests(unittest.TestCase):
    def test_constant_and_one_direction(self):
        self.assertEqual(rsi([10] * 15), 50)
        self.assertEqual(rsi(list(range(1, 16))), 100)
        self.assertEqual(rsi(list(range(15, 0, -1))), 0)

    def test_mixed_changes(self):
        closes = [10, 12, 11, 14, 14, 12, 13, 11, 12, 11, 14, 13, 15, 12, 13]
        self.assertAlmostEqual(rsi(closes), 100 * 13 / 23)

    def test_extreme_finite_prices(self):
        self.assertEqual(rsi([1e308, 1.7e308] * 7 + [1e308]), 50)
        self.assertEqual(rsi([5e-324, 1e-323] * 7 + [5e-324]), 50)

    def test_invalid_inputs(self):
        for closes in ([1] * 14, [1] * 16, [1] * 14 + [0], [1] * 14 + [-1],
                       [1] * 14 + [float("nan")], [1] * 14 + [float("inf")]):
            with self.subTest(closes=closes), self.assertRaises(ValueError):
                rsi(closes)


if __name__ == "__main__":
    unittest.main()
