import math
import unittest
from decimal import Decimal
from fractions import Fraction

from fees31 import fees


class FeesTests(unittest.TestCase):
    def test_no_changes_or_changes_at_threshold_are_free(self):
        self.assertEqual(fees([100, 200, 300, 400], [100, 200, 300, 400], 1), 0)
        self.assertEqual(fees([0, 0, 0, 0], [1e-8] * 4, 2), 0)
        self.assertEqual(fees([0, 0, 0, 0], [Decimal("1e-8")] * 4, 1), 0)
        self.assertEqual(fees([0, 0, 0, 0], [math.nextafter(1e-8, 0)] * 4, 1), 0)
        self.assertGreater(fees([0] * 4, [0, Decimal("1.000000000000000001e-8"), 0, 0], 1), 0.35)

    def test_each_asset_and_threshold_above(self):
        above = math.nextafter(1e-8, math.inf)
        for index in range(4):
            with self.subTest(index=index):
                after = [0, 0, 0, 0]
                after[index] = above
                expected = above * 0.001 if index == 0 else above * 0.0003 + 0.35
                self.assertTrue(math.isclose(fees([0, 0, 0, 0], after, 1), expected, rel_tol=1e-15))

    def test_buys_and_sells_and_multiplier(self):
        before = [1000, 500, 300, 100]
        after = [500, 700, 100, 200]
        expected = 0.5 + (0.06 + 0.35) * 2 + 0.03 + 0.35
        self.assertAlmostEqual(fees(before, after, 1), expected)
        self.assertAlmostEqual(fees(after, before, 2), expected * 2)

    def test_sequence_and_numeric_types(self):
        self.assertAlmostEqual(fees((0, 0, 0, 0), [Decimal("100"), Fraction(100), 0, 0], 1.0), 0.48)

    def test_large_finite_values_do_not_lose_small_changes(self):
        large = 10 ** 400
        self.assertAlmostEqual(fees([large, 0, 0, 0], [large + 1, 0, 0, 0], 1), 0.001)
        self.assertEqual(fees([0] * 4, [large, 0, 0, 0], 2), Fraction(large, 500))

    def test_invalid_notionals(self):
        valid = [0, 0, 0, 0]
        invalid = [
            None, 1, "1234", b"1234", [0] * 3, [0] * 5, {0: 0, 1: 0, 2: 0, 3: 0},
            [0, 0, 0, -1], [0, 0, math.nan, 0], [0, 0, math.inf, 0],
            [0, 0, -math.inf, 0], [0, 0, "1", 0], [0, 0, True, 0], [0, 0, 1j, 0],
            [0, 0, Decimal("NaN"), 0], [0, 0, Decimal("sNaN"), 0],
            [0, 0, Decimal("Infinity"), 0],
        ]
        for value in invalid:
            with self.subTest(value=value):
                with self.assertRaises(ValueError):
                    fees(value, valid, 1)
                with self.assertRaises(ValueError):
                    fees(valid, value, 1)

    def test_invalid_multiplier(self):
        for mult in (0, 3, -1, 1.5, True, False, "1", None, math.nan, math.inf,
                     Decimal("NaN"), Decimal("sNaN"), Decimal("Infinity")):
            with self.subTest(mult=mult):
                with self.assertRaises(ValueError):
                    fees([0] * 4, [0] * 4, mult)


if __name__ == "__main__":
    unittest.main()
