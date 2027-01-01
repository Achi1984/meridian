import math
import unittest

from risk import weight


class RiskWeightTest(unittest.TestCase):
    def setUp(self):
        self.a = [-0.01, 0.01] * 126
        self.b = [-0.04, 0.04] * 126

    def test_ratio_cap_and_zero_numerator(self):
        self.assertAlmostEqual(weight(self.a, self.b), 0.25)
        self.assertEqual(weight(self.b, self.a), 1.0)
        self.assertEqual(weight(self.a, self.a), 1.0)
        self.assertEqual(weight([0.0] * 252, self.b), 0.0)

    def test_only_last_252_values_affect_volatility(self):
        self.assertAlmostEqual(weight([1000.0] + self.a, [0.0] + self.b), 0.25)

    def test_invalid_lengths_and_container_types(self):
        for a, b in ((self.a[:-1], self.b[:-1]), (self.a, self.b[:-1]),
                     (tuple(self.a), self.b), (None, self.b)):
            with self.subTest(a_type=type(a), b_length=len(b)):
                with self.assertRaises(ValueError):
                    weight(a, b)

    def test_invalid_values_anywhere_in_either_list(self):
        for invalid in (None, "0.01", True, complex(1, 0), math.nan,
                        math.inf, -math.inf, 10**400):
            for side in (0, 1):
                for position in (0, -1):
                    a, b = [0.0] + self.a, [0.0] + self.b
                    (a, b)[side][position] = invalid
                    with self.subTest(value=invalid, side=side, position=position):
                        with self.assertRaises(ValueError):
                            weight(a, b)

    def test_zero_denominator(self):
        with self.assertRaises(ValueError):
            weight(self.a, [0.01] * 252)

    def test_finite_values_with_overflowing_standard_deviation(self):
        extreme = [float.fromhex("0x1.fffffffffffffp+1023"),
                   -float.fromhex("0x1.fffffffffffffp+1023")] * 126
        self.assertEqual(weight(extreme, extreme), 1.0)
        self.assertEqual(weight(extreme, [0.0, 5e-324] * 126), 1.0)
        self.assertEqual(weight([0.0] * 252, extreme), 0.0)
        with self.assertRaises(ValueError):
            weight(extreme, [0.0] * 252)

    def test_subnormal_volatility_does_not_round_to_zero(self):
        tiny = [0.0] * 251 + [5e-324]
        self.assertEqual(weight(tiny, tiny), 1.0)
        self.assertEqual(weight([0.0] * 252, tiny), 0.0)


if __name__ == "__main__":
    unittest.main()
