import unittest
from decimal import Decimal
from fractions import Fraction

from passive_ref import hold


class PassiveReferenceTest(unittest.TestCase):
    def test_partial_position_and_both_fees(self):
        values = hold([100, 120, 80], 0.5, 0.1)
        self.assertEqual(len(values), 3)
        for actual, expected in zip(values, [500 + 500 / 1.1,
                                             500 + 600 / 1.1,
                                             500 + 400 / 1.1 * 0.9]):
            self.assertAlmostEqual(actual, expected)

    def test_full_allocation_and_no_fee(self):
        self.assertEqual(hold([100, 150, 200], 1, 0), [1000, 1500, 2000])

    def test_cash_only_and_fee_on_flat_market(self):
        self.assertEqual(hold([100, 200], 0, 0.5), [1000, 1000])
        values = hold([100, 100], 1, 0.1)
        self.assertAlmostEqual(values[0], 1000 / 1.1)
        self.assertAlmostEqual(values[1], 1000 / 1.1 * 0.9)

    def test_standard_library_numeric_types(self):
        self.assertEqual(hold([Decimal("100"), Fraction(200)], Fraction(1, 2),
                              Decimal("0")), [1000, 1500])

    def test_invalid_inputs(self):
        for prices in ([], [1], [1, 0], [-1, 1], [1, float("nan")],
                       [float("inf"), 1], [1, "2"], [True, 1]):
            with self.subTest(prices=prices), self.assertRaises(ValueError):
                hold(prices, 0.5, 0.01)
        for fraction in (-0.1, 1.1, float("nan"), float("inf"), "0.5", True):
            with self.subTest(fraction=fraction), self.assertRaises(ValueError):
                hold([1, 2], fraction, 0)
        for fee in (-0.1, 1, float("nan"), float("inf"), "0.1", True):
            with self.subTest(fee=fee), self.assertRaises(ValueError):
                hold([1, 2], 0.5, fee)


if __name__ == "__main__":
    unittest.main()
