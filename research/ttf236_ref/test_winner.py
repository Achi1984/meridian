import math
import unittest

from winner import winner


class WinnerTests(unittest.TestCase):
    def test_strict_positive_and_btc_comparison(self):
        cases = [
            ((100, 120, 100, 110), True),
            ((100, 120, 100, 120), False),
            ((100, 110, 100, 120), False),
            ((100, 100, 100, 90), False),
            ((100, 90, 100, 80), False),
            ((100, 110, 100, 100), True),
            ((100, 110, 100, 90), True),
            ((100, 120, 200, 240), False),
        ]
        for prices, expected in cases:
            with self.subTest(prices=prices):
                self.assertIs(winner(*prices), expected)

    def test_extreme_and_close_finite_prices(self):
        self.assertTrue(winner(1e-300, 1e300, 1e-300, 1e299))
        self.assertFalse(winner(1e-300, 1e300, 1e-300, 1e300))
        self.assertTrue(winner(1.0, math.nextafter(1.0, math.inf), 1.0, 1.0))

    def test_invalid_prices(self):
        for index in range(4):
            for value in (0, -1, math.inf, -math.inf, math.nan):
                prices = [100, 110, 100, 105]
                prices[index] = value
                with self.subTest(index=index, value=value):
                    with self.assertRaises(ValueError):
                        winner(*prices)


if __name__ == "__main__":
    unittest.main()
