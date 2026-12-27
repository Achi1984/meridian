import unittest

from cash import interest


class InterestTests(unittest.TestCase):
    def test_annual_percentage_rate_and_simple_actual_days(self):
        self.assertAlmostEqual(interest(1000, 4.5, 365), 40)
        self.assertAlmostEqual(interest(1000, 4.5, 30), 40 * 30 / 365)
        self.assertAlmostEqual(interest(1000, 4.5, 366), 40 * 366 / 365)
        self.assertAlmostEqual(interest(1000, 4.5, 730), 80)

    def test_rate_floor_and_zero_inputs(self):
        for rate in (-1, 0, 0.49, 0.5):
            with self.subTest(rate=rate):
                self.assertEqual(interest(1000, rate, 365), 0)
        self.assertAlmostEqual(interest(1000, 0.6, 365), 1)
        self.assertEqual(interest(0, 4.5, 365), 0)
        self.assertEqual(interest(1000, 4.5, 0), 0)

    def test_invalid_balance_and_nonfinite_rate(self):
        for balance in (-1, float("nan"), float("inf"), -float("inf")):
            with self.subTest(balance=balance):
                with self.assertRaises(ValueError):
                    interest(balance, 4.5, 365)
        for rate in (float("nan"), float("inf"), -float("inf")):
            with self.subTest(rate=rate):
                with self.assertRaises(ValueError):
                    interest(1000, rate, 365)

    def test_days_must_be_nonnegative_integer(self):
        for days in (-1, 1.5, 1.0, True, False):
            with self.subTest(days=days):
                with self.assertRaises(ValueError):
                    interest(1000, 4.5, days)


if __name__ == "__main__":
    unittest.main()
