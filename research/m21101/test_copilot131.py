import unittest
from decimal import Decimal
from fractions import Fraction

from copilot131 import shares


class VarianceSharesTest(unittest.TestCase):
    def test_covariance_attribution_and_sum(self):
        core, sat = shares([1, 2, 3], [2, 0, 4])
        self.assertEqual((core, sat), (Fraction(2, 7), Fraction(5, 7)))
        self.assertEqual(core + sat, 1)

    def test_negative_share_and_no_clipping(self):
        self.assertEqual(shares([0, 2, 4], [0, -1, -2]), (2, -1))

    def test_constant_component_and_translation(self):
        self.assertEqual(shares([4, 4, 4], [1, 2, 3]), (0, 1))
        self.assertEqual(shares([10, 12, 14], [-7, -8, -9]), (2, -1))

    def test_two_samples_without_rounding(self):
        self.assertEqual(shares([0, 1], [0, 2]), (Fraction(1, 3), Fraction(2, 3)))

    def test_numeric_sequences_and_decimal_values(self):
        self.assertEqual(
            shares((Decimal("0"), Decimal("0.1")), range(2)),
            (Fraction(1, 11), Fraction(10, 11)),
        )

    def test_extreme_finite_values_do_not_underflow_or_overflow(self):
        for scale in (1e-300, 1e300):
            with self.subTest(scale=scale):
                self.assertEqual(shares([0, scale], [0, scale]), (Fraction(1, 2),) * 2)

    def test_invalid_inputs(self):
        cases = [
            ([], []),
            ([1], [2]),
            ([1, 2], [1]),
            (None, [1, 2]),
            ("12", [1, 2]),
            ([1, "2"], [1, 2]),
            ([True, 2], [1, 2]),
            ([1, complex(2)], [1, 2]),
            ([1, float("nan")], [1, 2]),
            ([1, float("inf")], [1, 2]),
            ([1, Decimal("-Infinity")], [1, 2]),
            ([1, 2], [2, 1]),
            ([1, 1], [2, 2]),
        ]
        for core, sat in cases:
            with self.subTest(core=core, sat=sat):
                with self.assertRaises(ValueError):
                    shares(core, sat)


if __name__ == "__main__":
    unittest.main()
