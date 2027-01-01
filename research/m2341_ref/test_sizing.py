import math
import unittest
from decimal import Decimal
from fractions import Fraction

from research.m2341_ref.sizing import weight


class WeightTests(unittest.TestCase):
    def test_sample_volatility_and_annualization(self):
        prices = [100 if index % 2 == 0 else 110 for index in range(21)]
        expected = 0.10 / math.sqrt(365 * 20 / 19 * (21 / 220) ** 2)
        self.assertAlmostEqual(weight(prices), expected)

    def test_cap_and_zero_volatility(self):
        self.assertEqual(weight([100 if i % 2 == 0 else 100.01 for i in range(21)]), 1.0)
        self.assertEqual(weight([100] * 21), 0.0)
        self.assertEqual(weight([2 ** i for i in range(21)]), 0.0)
        self.assertEqual(weight([Fraction(101, 100) ** i for i in range(21)]), 0.0)

    def test_target_boundary_and_scale_invariance(self):
        below = [100 if i % 2 == 0 else 100.5 for i in range(21)]
        above = [100 if i % 2 == 0 else 100.6 for i in range(21)]
        self.assertEqual(weight(below), 1.0)
        self.assertLess(weight(above), 1.0)
        self.assertAlmostEqual(weight(above), weight([price * 10 for price in above]))

    def test_extreme_finite_prices_do_not_overflow(self):
        prices = [1e-150 if i % 2 == 0 else 1e150 for i in range(21)]
        expected = 0.20 / math.sqrt(365 * 20 / 19) * 1e-300
        self.assertAlmostEqual(weight(prices) / expected, 1.0)

    def test_rejects_invalid_inputs(self):
        for prices in (None, tuple([1] * 21), iter([1] * 21), [], [1] * 20, [1] * 22):
            with self.subTest(prices=prices), self.assertRaises(ValueError):
                weight(prices)
        for invalid in (0, -1, float("nan"), float("inf"), -float("inf"),
                        Decimal("NaN"), Decimal("Infinity"), None, "1", True, 1j, [1]):
            with self.subTest(invalid=invalid), self.assertRaises(ValueError):
                weight([1] * 20 + [invalid])


if __name__ == "__main__":
    unittest.main()
