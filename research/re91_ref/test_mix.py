import unittest
from decimal import Decimal
from fractions import Fraction

from mix import combine


class CombineTests(unittest.TestCase):
    def test_synthetic_account_series(self):
        first = [500, 450, 625.5]
        second = [500, 550, 475.5]
        self.assertEqual(combine(first, second), [1000, 1000, 1101])
        self.assertEqual(first, [500, 450, 625.5])
        self.assertEqual(second, [500, 550, 475.5])

    def test_single_point_and_decimal_balances(self):
        self.assertEqual(combine([500], [500]), [1000])
        self.assertEqual(
            combine([Decimal("500"), Decimal("499.90")],
                    [Decimal("500"), Decimal("500.15")]),
            [Decimal("1000"), Decimal("1000.05")],
        )

    def test_mixed_and_large_numeric_balances(self):
        large = 10 ** 400
        self.assertEqual(
            combine([500, Decimal("600.25"), large],
                    [500, 600.0, large]),
            [1000, Fraction(4801, 4), 2 * large],
        )

    def test_invalid_series(self):
        for first, second in (([], []), ([500], []), ([500], [500, 600]),
                              ((500,), [500]), ([500], (500,))):
            with self.subTest(first=first, second=second):
                with self.assertRaises(ValueError):
                    combine(first, second)

    def test_invalid_balances(self):
        for invalid in (0, -1, float("inf"), float("-inf"), float("nan"),
                        Decimal("NaN"), Decimal("sNaN"), True, "500", None):
            with self.subTest(invalid=invalid):
                for first, second in (([500, invalid], [500, 500]),
                                      ([500, 500], [500, invalid]),
                                      ([invalid], [500]), ([500], [invalid])):
                    with self.assertRaises(ValueError):
                        combine(first, second)

    def test_both_accounts_must_start_at_500(self):
        for first, second in (([499], [500]), ([500], [501])):
            with self.subTest(first=first, second=second):
                with self.assertRaises(ValueError):
                    combine(first, second)


if __name__ == "__main__":
    unittest.main()
