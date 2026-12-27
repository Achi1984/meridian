import math
import unittest

from income import income


class IncomeTests(unittest.TestCase):
    def test_full_rate_and_half_percentage_point_reduction(self):
        self.assertEqual(income(1000, 5, 365), (50, 45))

    def test_act_365_scales_linearly_with_days(self):
        self.assertEqual(income(1000, 5, 182.5), (25, 22.5))

    def test_interest_rates_have_zero_floor(self):
        self.assertEqual(income(1000, 0.5, 365), (5, 0))
        self.assertEqual(income(1000, -1, 365), (0, 0))

    def test_zero_cash_or_days_returns_zero(self):
        self.assertEqual(income(0, 5, 365), (0, 0))
        self.assertEqual(income(1000, 5, 0), (0, 0))

    def test_rejects_negative_cash_or_days(self):
        for args in ((-1, 5, 365), (1000, 5, -1)):
            with self.subTest(args=args), self.assertRaises(ValueError):
                income(*args)

    def test_rejects_non_numeric_boolean_and_non_finite_inputs(self):
        for args in (
            ("1000", 5, 365),
            (1000, True, 365),
            (1000, 5, math.inf),
            (1000, math.nan, 365),
        ):
            with self.subTest(args=args), self.assertRaises(ValueError):
                income(*args)


if __name__ == "__main__":
    unittest.main()
