import math
import unittest

from trend_ref import trend


class TrendTests(unittest.TestCase):
    def test_sample_volatility_trend_and_acceleration(self):
        opens = [1.0] * 11 + [2.0**i for i in range(1, 11)]
        volatility, strength, acceleration = trend(opens, 1)
        self.assertAlmostEqual(volatility, math.log(2) * math.sqrt(5 / 19))
        self.assertAlmostEqual(strength, math.sqrt(19))
        self.assertAlmostEqual(acceleration, 10 * math.log(2))

        short = trend(opens, -1)
        self.assertAlmostEqual(short[0], volatility)
        self.assertAlmostEqual(short[1], -strength)
        self.assertAlmostEqual(short[2], -acceleration)

    def test_acceleration_uses_chronological_blocks(self):
        opens = [2.0**i for i in range(11)] + [2.0**10] * 10
        volatility, strength, acceleration = trend(opens, 1)
        self.assertAlmostEqual(volatility, math.log(2) * math.sqrt(5 / 19))
        self.assertAlmostEqual(strength, math.sqrt(19))
        self.assertAlmostEqual(acceleration, -10 * math.log(2))

    def test_rejects_invalid_inputs_and_zero_volatility(self):
        for opens, side in [
            ([1.0] * 20, 1),
            ([1.0] * 22, 1),
            ([1.0] * 21, 1),
            ([2.0**i for i in range(21)], 1),
            ([1.0] * 20 + [0.0], 1),
            ([1.0] * 20 + [-1.0], 1),
            ([1.0] * 20 + [math.nan], 1),
            ([1.0] * 20 + [math.inf], 1),
            ([1.0] * 20 + [2.0], 0),
            ([1.0] * 20 + [2.0], True),
        ]:
            with self.subTest(opens=opens, side=side):
                with self.assertRaises(ValueError):
                    trend(opens, side)

    def test_extreme_positive_opens_produce_finite_results(self):
        opens = [1e-300, 1e300] * 10 + [1e-300]
        volatility, strength, acceleration = trend(opens, 1)
        self.assertTrue(math.isfinite(volatility))
        self.assertAlmostEqual(strength, 0)
        self.assertAlmostEqual(acceleration, 0)

    def test_adjacent_floats_preserve_small_returns(self):
        opens = [1.0] * 20 + [math.nextafter(1.0, math.inf)]
        volatility, strength, acceleration = trend(opens, 1)
        self.assertGreater(volatility, 0)
        self.assertAlmostEqual(strength, 1.0)
        self.assertGreater(acceleration, 0)


if __name__ == "__main__":
    unittest.main()
