import unittest

from strength_ref import residual


def prices_from_returns(returns):
    prices = [100.0]
    for value in returns:
        prices.append(prices[-1] * (1 + value))
    return prices


class StrengthRefTests(unittest.TestCase):
    def test_beta_uses_first_97_prices_and_residual_uses_last_four_periods(self):
        btc_returns = [0.01 if index % 2 == 0 else 0.02 for index in range(96)]
        alt_returns = [1.25 * value + 0.003 for value in btc_returns]
        btc = prices_from_returns(btc_returns)
        alt = prices_from_returns(alt_returns)
        for _ in range(4):
            btc.append(btc[-1] * 1.002)
            alt.append(alt[-1] * 1.01)

        expected = 1.01**4 - 1 - 1.25 * (1.002**4 - 1)
        self.assertAlmostEqual(residual(alt, btc), expected, places=12)

    def test_requires_101_finite_positive_prices(self):
        valid = [100.0] * 101
        for values in (valid[:-1], valid + [100.0]):
            with self.subTest(length=len(values)), self.assertRaises(ValueError):
                residual(values, valid)

        for invalid in (0.0, -1.0, float("nan"), float("inf"), "100.0", True):
            values = valid.copy()
            values[30] = invalid
            with self.subTest(value=invalid), self.assertRaises(ValueError):
                residual(values, valid)

    def test_rejects_zero_btc_return_variance(self):
        alt = prices_from_returns([0.01] * 100)
        btc = prices_from_returns([0.01] * 100)
        with self.assertRaises(ValueError):
            residual(alt, btc)


if __name__ == "__main__":
    unittest.main()
