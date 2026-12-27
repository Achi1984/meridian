import math
import unittest

from research.m22181_ref.outcome import net


class OutcomeTests(unittest.TestCase):
    def test_long_and_short_include_funding_and_both_fill_costs(self):
        for bp, long_expected, short_expected in (
            (7, 9.353, -9.647),
            (14, 9.206, -9.794),
        ):
            with self.subTest(bp=bp):
                self.assertAlmostEqual(net(100, 110, 0.5, bp, 1), long_expected)
                self.assertAlmostEqual(net(100, 110, 0.5, bp, -1), short_expected)

    def test_negative_funding_and_falling_price(self):
        self.assertAlmostEqual(net(200, 180, -1, 7, 1), -9.633)
        self.assertAlmostEqual(net(200, 180, -1, 7, -1), 9.367)

    def test_flat_price_charges_both_fills(self):
        for side in (-1, 1):
            self.assertAlmostEqual(net(50, 50, 0, 7, side), -0.14)
            self.assertAlmostEqual(net(50, 50, 0, 14, side), -0.28)

    def test_extreme_finite_inputs_do_not_overflow_intermediate_values(self):
        self.assertAlmostEqual(net(1e-320, 1e-320, 0, 7, 1), -0.14)
        self.assertAlmostEqual(net(1e308, 1e308, 0, 7, -1), -0.14)
        with self.assertRaises(ValueError):
            net(1e-300, 1e300, 0, 7, 1)

    def test_invalid_inputs_raise_value_error(self):
        valid = [100, 110, 0.5, 7, 1]
        for index in range(len(valid)):
            for value in (None, "1", True, math.nan, math.inf, -math.inf, 1j):
                inputs = valid.copy()
                inputs[index] = value
                with self.subTest(index=index, value=value):
                    with self.assertRaises(ValueError):
                        net(*inputs)

        for index, value in ((0, 0), (0, -1), (1, 0), (1, -1), (3, 0),
                             (3, 8), (4, 0), (4, 2)):
            inputs = valid.copy()
            inputs[index] = value
            with self.subTest(index=index, value=value):
                with self.assertRaises(ValueError):
                    net(*inputs)


if __name__ == "__main__":
    unittest.main()
