import math
import unittest

from weak_ref import residual


def prices(returns, start=100):
    result = [start]
    for value in returns:
        result.append(result[-1] * (1 + value))
    return result


class ResidualTests(unittest.TestCase):
    def test_centered_beta_and_compounded_four_bar_return(self):
        btc_fit = [0.01 if i % 2 else -0.01 for i in range(96)]
        alt_fit = [0.005 + 2 * value for value in btc_fit]
        btc = prices(btc_fit + [0.10, -0.04, 0.02, 0.03])
        alt = prices(alt_fit + [0.03, 0.01, -0.02, 0.04])
        before = (alt[:], btc[:])

        expected = (1.03 * 1.01 * 0.98 * 1.04 - 1) - 2 * (
            1.10 * 0.96 * 1.02 * 1.03 - 1
        )
        self.assertAlmostEqual(residual(alt, btc), expected, places=12)
        self.assertEqual((alt, btc), before)

    def test_negative_beta_and_different_price_scales(self):
        btc_fit = [0.02 if i % 2 else -0.01 for i in range(96)]
        alt_fit = [0.003 - 1.5 * value for value in btc_fit]
        btc = prices(btc_fit + [0, 0, 0, 0.08], 50000)
        alt = prices(alt_fit + [0, 0, 0, -0.05], 2)
        self.assertAlmostEqual(residual(alt, btc), -0.05 + 1.5 * 0.08, places=12)

    def test_rejects_invalid_lengths_and_prices(self):
        valid = prices([0.01 if i % 2 else -0.01 for i in range(100)])
        for invalid in (valid[:-1], valid + [100]):
            with self.subTest(length=len(invalid)), self.assertRaises(ValueError):
                residual(invalid, valid)
            with self.subTest(btc_length=len(invalid)), self.assertRaises(ValueError):
                residual(valid, invalid)
        for value in (0, -1, math.nan, math.inf, -math.inf):
            for position in (0, 96, 100):
                invalid = valid[:]
                invalid[position] = value
                with self.subTest(value=value, position=position), self.assertRaises(ValueError):
                    residual(invalid, valid)
                with self.subTest(btc=value, position=position), self.assertRaises(ValueError):
                    residual(valid, invalid)

    def test_rejects_zero_btc_variance(self):
        with self.assertRaises(ValueError):
            residual([100] * 101, [100] * 101)


if __name__ == "__main__":
    unittest.main()
