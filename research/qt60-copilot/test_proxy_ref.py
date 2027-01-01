import unittest

from proxy_ref import proxy


class ProxyTest(unittest.TestCase):
    def test_long_and_short_on_rising_and_falling_prices(self):
        for side, exit_price, expected in (
            (1, 110, 100),
            (-1, 110, -100),
            (1, 90, -100),
            (-1, 90, 100),
        ):
            with self.subTest(side=side, exit=exit_price):
                self.assertAlmostEqual(proxy(100, exit_price, side, 0, 0), expected)

    def test_fees_apply_to_entry_and_exit_notional(self):
        for bp, expected in ((7, 98.53), (14, 97.06)):
            with self.subTest(bp=bp):
                self.assertAlmostEqual(proxy(100, 110, 1, 0, bp), expected)
                self.assertAlmostEqual(proxy(100, 110, -1, 0, bp), expected - 200)

    def test_signed_funding_is_subtracted(self):
        self.assertAlmostEqual(proxy(100, 100, 1, 2.5, 7), -3.9)
        self.assertAlmostEqual(proxy(100, 100, -1, -2.5, 7), 1.1)

    def test_invalid_prices_and_side(self):
        for entry, exit_price in ((0, 100), (-1, 100), (100, 0), (100, -1),
                                  (float("nan"), 100), (100, float("inf"))):
            with self.subTest(entry=entry, exit=exit_price):
                with self.assertRaises(ValueError):
                    proxy(entry, exit_price, 1, 0, 0)
        for side in (0, 2, -2):
            with self.subTest(side=side):
                with self.assertRaises(ValueError):
                    proxy(100, 100, side, 0, 0)


if __name__ == "__main__":
    unittest.main()
