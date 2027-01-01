import math
import unittest

from costs import net


class NetTests(unittest.TestCase):
    def test_zero_fees(self):
        self.assertEqual(net(100, 100, 0), 0)
        self.assertAlmostEqual(net(100, 125, 0), 0.25)
        self.assertAlmostEqual(net(100, 80, 0), -0.2)

    def test_full_account_cash_and_sale_fees(self):
        for bps in (7, 21, 1000):
            for exit_price in (80, 100, 120):
                with self.subTest(bps=bps, exit_price=exit_price):
                    cash = 1000
                    fee = bps / 10000
                    units = cash / (100 * (1 + fee))
                    proceeds = units * exit_price
                    expected = (proceeds - proceeds * fee) / cash - 1
                    self.assertAlmostEqual(net(100, exit_price, bps), expected)

    def test_fee_bounds(self):
        self.assertAlmostEqual(net(1, 1, 9999), 1 / 19999 - 1)
        for bps in (-1, 10000, 10001, math.inf, -math.inf, math.nan):
            with self.subTest(bps=bps), self.assertRaises(ValueError):
                net(100, 100, bps)

    def test_break_even_includes_both_fees(self):
        fee = 21 / 10000
        self.assertAlmostEqual(net(100, 100 * (1 + fee) / (1 - fee), 21), 0)

    def test_invalid_prices(self):
        for price in (0, -1, math.inf, -math.inf, math.nan):
            for args in ((price, 100, 7), (100, price, 7)):
                with self.subTest(args=args), self.assertRaises(ValueError):
                    net(*args)

    def test_large_price_ratio_with_representable_return(self):
        result = net(0.1, 1e308, 9999)
        self.assertTrue(math.isfinite(result))
        self.assertAlmostEqual(result / 1e308, 10 / 19999)

    def test_return_outside_float_range(self):
        self.assertEqual(net(0.1, 1e308, 0), math.inf)


if __name__ == "__main__":
    unittest.main()
