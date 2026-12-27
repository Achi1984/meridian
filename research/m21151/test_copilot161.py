import unittest
from decimal import Decimal
from fractions import Fraction

from copilot161 import factor


class ContributionFactorTest(unittest.TestCase):
    def test_incomplete_windows_remain_unscaled(self):
        for size in (0, 1, 19):
            with self.subTest(size=size):
                self.assertEqual(factor([0] * size, list(range(size))), 1)

    def test_strict_forty_percent_boundary(self):
        core = [0, 3] * 10
        for satellite, expected in ((Fraction(199, 100), 1), (2, 1), (Fraction(201, 100), 0.5)):
            with self.subTest(satellite=satellite):
                self.assertEqual(factor(core, [0, satellite] * 10), expected)

    def test_covariance_not_satellite_variance(self):
        self.assertEqual(factor([0, 2] * 10, [0, -1] * 10), 1)
        self.assertEqual(factor([0, -1] * 10, [0, 2] * 10), 0.5)
        self.assertEqual(factor([7, 7] * 10, [4, 5] * 10), 0.5)

    def test_zero_total_variance(self):
        self.assertEqual(factor([0, 1] * 10, [1, 0] * 10), 1)
        self.assertEqual(factor([1] * 20, [2] * 20), 1)

    def test_numeric_sequences_and_extreme_values(self):
        self.assertEqual(factor(tuple([Decimal("0"), Decimal("0.3")] * 10),
                                tuple([Decimal("0"), Decimal("0.2")] * 10)), 1)
        self.assertEqual(factor([0, 3.0] * 10, [0, 2.0] * 10), 1)
        self.assertEqual(factor([0, 0.6] * 10, [0, 0.4] * 10), 0.5)
        for scale in (1e-300, 1e300):
            with self.subTest(scale=scale):
                self.assertEqual(factor([0, scale] * 10, [0, scale] * 10), 0.5)

    def test_invalid_inputs_even_with_incomplete_windows(self):
        cases = [
            (None, []),
            ([], None),
            ("", []),
            (bytearray(), []),
            (iter([]), []),
            ([1], []),
            ([0] * 20, [0] * 19),
            ([0] * 21, [0] * 21),
            ([1], ["1"]),
            ([True], [0]),
            ([0], [True]),
            ([complex(1)], [0]),
            ([float("nan")], [0]),
            ([float("inf")], [0]),
            ([Decimal("-Infinity")], [0]),
            ([0], [Decimal("NaN")]),
            ([0], [Decimal("sNaN")]),
        ]
        for core, sat in cases:
            with self.subTest(core=core, sat=sat):
                with self.assertRaises(ValueError):
                    factor(core, sat)


if __name__ == "__main__":
    unittest.main()
