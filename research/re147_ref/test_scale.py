import unittest
from decimal import Decimal

from scale import scale


class ScaleTests(unittest.TestCase):
    def test_zero_volatility_returns_unmodified_q(self):
        self.assertEqual(scale(0.75, [0.01] * 63), 0.75)

    def test_decimal_returns_are_accepted(self):
        self.assertEqual(scale(Decimal("0.5"), [Decimal("0.01")] * 63), 0.5)

    def test_volatility_below_target_does_not_reduce_q(self):
        returns = [0.001 if index % 2 else -0.001 for index in range(63)]
        self.assertEqual(scale(0.5, returns), 0.5)

    def test_high_volatility_is_capped_using_sample_standard_deviation(self):
        returns = [0.0] * 62 + [0.2]
        self.assertAlmostEqual(scale(1, returns), 0.25)
        self.assertAlmostEqual(scale(0.5, returns), 0.125)

    def test_q_must_be_an_allowed_fraction(self):
        for q in (0, 0.3, True, float("nan")):
            with self.subTest(q=q), self.assertRaises(ValueError):
                scale(q, [0.0] * 63)

    def test_returns_must_be_a_list_of_63_finite_values(self):
        for returns in ([0.0] * 62, tuple([0.0] * 63)):
            with self.subTest(returns_type=type(returns).__name__), self.assertRaises(ValueError):
                scale(1, returns)

        for invalid in (float("nan"), float("inf"), "0.01"):
            returns = [0.0] * 62 + [invalid]
            with self.subTest(invalid=invalid), self.assertRaises(ValueError):
                scale(1, returns)


if __name__ == "__main__":
    unittest.main()
