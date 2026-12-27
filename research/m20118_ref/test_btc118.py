import unittest
from decimal import Decimal
from fractions import Fraction

from btc118 import weight


class WeightTests(unittest.TestCase):
    def test_below_equal_and_above_mean(self):
        self.assertEqual(weight([100] * 199 + [99]), 0.5)
        self.assertEqual(weight([100] * 200), 1.0)
        self.assertEqual(weight([100] * 199 + [101]), 1.0)

    def test_last_close_is_yesterday_and_all_200_count(self):
        closes = [200] + [100] * 198 + [100]
        self.assertEqual(weight(closes), 0.5)
        self.assertEqual(weight(list(reversed(closes))), 1.0)
        self.assertEqual(weight(iter(closes)), 0.5)

    def test_exact_comparison_and_large_finite_values(self):
        self.assertEqual(weight([Fraction(2, 1)] * 199 + [Fraction(2) - Fraction(1, 10**30)]), 0.5)
        self.assertEqual(weight([Decimal("1e1000")] * 200), 1.0)
        self.assertEqual(weight([1e308] * 199 + [9e307]), 0.5)

    def test_invalid_length_or_input(self):
        for closes in (None, [], [1] * 199, [1] * 201, set(range(1, 201)),
                       dict.fromkeys(range(1, 201))):
            with self.subTest(closes=closes):
                with self.assertRaises(ValueError):
                    weight(closes)

    def test_invalid_prices(self):
        for value in (0, -1, float("nan"), float("inf"), float("-inf"),
                      Decimal("NaN"), Decimal("Infinity"), None, "1", True, 1j):
            with self.subTest(value=value):
                with self.assertRaises(ValueError):
                    weight([1] * 199 + [value])


if __name__ == "__main__":
    unittest.main()
